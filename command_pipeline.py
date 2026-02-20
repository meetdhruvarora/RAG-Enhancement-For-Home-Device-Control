"""
Command processing pipeline for Knowledge Graph RAG
Transforms user commands into device actions using embeddings + graph reasoning
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Dict, Any, Tuple
import logging
import re
import time

from neo4j import GraphDatabase

from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
from embedding_generator import EmbeddingGenerator
from agents.intent_agent import IntentUnderstandingAgent, IntentGraph
from agents.dialogue_agent import DialogueManagerAgent
from agents.context_agent import ContextFusionAgent
from agents.scenario_agent import ScenarioComposerAgent
from agents.get_cypher_agent import GetCypherAgent
from agents.evaluation_agent import EvaluationAgent
from agents.experience_agent import ExperienceAgent
from agents.llm_client import create_llm_client, LLMClient
from agents.knowledge_enrichment_agent import KnowledgeEnrichmentAgent
from agents.cross_encoder_reranker import HybridReranker

logger = logging.getLogger(__name__)


EXPLICIT_KEYWORDS = [
    "turn on", "turn off", "switch on", "switch off",
    "power on", "power off", "activate", "deactivate",
    "set", "increase", "decrease", "dim", "brighten"
]

IMPLICIT_KEYWORDS = [
    "hot", "cold", "warm", "chilly", "humid",
    "watch", "monitor", "check", "detect",
    "feel", "feeling", "need", "want"
]

AMBIGUOUS_KEYWORDS = [
    "make", "prepare", "set up", "ready", "comfortable",
    "mode", "scene", "energy", "secure", "movie", "sleep"
]

# Removed hard thresholds - using confidence-based multi-candidate ranking instead
# Old values for reference: EXPLICIT=0.45, IMPLICIT=0.40
# New approach: Return top-N candidates with confidence scores, let system decide

# Soft thresholds for warnings only (not hard cutoffs)
EXPLICIT_LOW_CONFIDENCE = 0.45
IMPLICIT_LOW_CONFIDENCE = 0.40

# Multi-candidate settings
MAX_CANDIDATES_PER_METHOD = 5
MIN_CONFIDENCE_FOR_SINGLE_RESULT = 0.75  # Only return 1 device if very confident


@dataclass
class ActionPlan:
    """Final plan returned to automation layer"""
    command: str
    command_type: str
    reasoning: str
    items: List[Dict[str, Any]]
    similarity: Optional[float] = None
    scenario: Optional[str] = None


class CommandPipeline:
    """Main command processing pipeline (agentic edition)."""

    def __init__(
        self,
        uri: str = NEO4J_URI,
        user: str = NEO4J_USER,
        password: str = NEO4J_PASSWORD,
        use_llm: bool = True,
    ):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.llm_client: Optional[LLMClient] = None
        self.knowledge_agent = KnowledgeEnrichmentAgent(
            llm_client=None,
            use_llm=False,
        )
        self.embedder = EmbeddingGenerator(enrichment_agent=self.knowledge_agent)
        self.rooms = self._load_rooms()
        for room in self.rooms:
            self.knowledge_agent.enrich_room(room)
        logger.info("CommandPipeline initialized with %d rooms", len(self.rooms))

        # Initialize shared LLM client for agents
        if use_llm:
            try:
                self.llm_client = create_llm_client()
                self.knowledge_agent.llm = self.llm_client
                self.knowledge_agent.use_llm = True
                logger.info("LLM client initialized - agents will use LLM reasoning")
            except Exception as e:
                logger.warning(f"Failed to initialize LLM client: {e}. Agents will use rule-based fallback.")
                use_llm = False

        # Initialize agents with LLM support
        self.get_cypher_agent = GetCypherAgent(self.driver)
        self.context_agent = ContextFusionAgent(self.driver)
        self.device_keywords = self._build_device_keyword_map()
        room_alias_map = self.knowledge_agent.get_room_aliases_map()
        
        # Initialize hybrid re-ranker (rule-based + cross-encoder)
        logger.info("Initializing HybridReranker with cross-encoder model...")
        try:
            self.reranker = HybridReranker(cross_encoder_model='cross-encoder/ms-marco-MiniLM-L-6-v2')
            logger.info("✅ HybridReranker initialized successfully")
        except Exception as e:
            logger.warning(f"⚠️  Failed to load cross-encoder, falling back to rule-based only: {e}")
            self.reranker = None
        
        self.intent_agent = IntentUnderstandingAgent(
            explicit_keywords=EXPLICIT_KEYWORDS,
            implicit_keywords=IMPLICIT_KEYWORDS,
            ambiguous_keywords=AMBIGUOUS_KEYWORDS,
            device_keyword_map=self.device_keywords,
            known_rooms=self.rooms,
            room_aliases=room_alias_map,
            llm_client=self.llm_client,
            use_llm=use_llm,
            graph_tool=self.get_cypher_agent,
        )
        self.dialogue_manager = DialogueManagerAgent(
            llm_client=self.llm_client,
            use_llm=use_llm,
        )
        self.scenario_agent = ScenarioComposerAgent(
            llm_client=self.llm_client,
            use_llm=use_llm,
            graph_tool=self.get_cypher_agent,
            knowledge_agent=self.knowledge_agent,
        )
        self.evaluation_agent = EvaluationAgent(
            llm_client=self.llm_client,
            use_llm=use_llm,
        )
        self.experience_agent = ExperienceAgent()

    # ---------------------------------------------------------------------
    # Public API
    # ---------------------------------------------------------------------
    def process_command(self, command: str) -> ActionPlan:
        """Process a user command and return an action plan"""
        logger.info("=" * 80)
        logger.info("PIPELINE START | command='%s'", command)
        logger.info("=" * 80)
        
        pipeline_start = time.time()
        
        # Stage 1: Context Fusion (early) - gather context for intent understanding
        logger.info("--- STAGE 1: Context Gathering (Early) ---")
        early_context_start = time.time()
        early_context_response = self.context_agent.run(None)  # Get all rooms
        early_context = early_context_response.data if early_context_response.success else {}
        early_context_duration = time.time() - early_context_start
        
        # Stage 2: Intent Understanding (with graph context)
        logger.info("--- STAGE 2: Intent Understanding ---")
        intent_start = time.time()
        intent_response = self.intent_agent.run(command, graph_context=early_context)
        intent_duration = time.time() - intent_start
        
        if not intent_response.success:
            logger.error("INTENT FAILED | duration=%.3fs | reason=%s", 
                        intent_duration, intent_response.reasoning)
            return self._no_match_plan(None, "Intent parsing failed", fallback_command=command)
        
        intent = intent_response.data
        logger.info(
            "INTENT PARSED | duration=%.3fs | type=%s | room=%s | targets=%s",
            intent_duration,
            intent.intent_type,
            intent.room,
            intent.targets
        )
        
        # Enhanced routing decision logging
        logger.info("=" * 80)
        logger.info("🎯 QUERY ROUTING DECISION")
        logger.info("=" * 80)
        logger.info("Query Type: %s", intent.intent_type.upper())
        logger.info("Room: %s | Scope All Rooms: %s", intent.room or "None", intent.scope_all_rooms)
        logger.info("Target Devices: %s", intent.targets or "None")
        logger.info("Retrieval Hint: %s", intent.retrieval_hint)
        logger.info("Confidence: %.2f", intent.confidence)
        
        # Determine optimal handler
        if intent.intent_type == "explicit" and intent.room and intent.targets:
            logger.info("✅ RECOMMENDED ROUTE: Graph Hierarchical (Room→Device)")
            logger.info("   Reason: Room-specific + Device type specified")
        elif intent.intent_type == "explicit" and not intent.room and intent.targets:
            logger.info("✅ RECOMMENDED ROUTE: Type-Scope Search (all devices of type)")
            logger.info("   Reason: No room specified, device type known")
        elif intent.intent_type == "implicit":
            logger.info("✅ RECOMMENDED ROUTE: Capability Inference")
            logger.info("   Reason: Implicit action requiring capability mapping")
        elif intent.intent_type == "ambiguous":
            logger.info("✅ RECOMMENDED ROUTE: Scenario Composition (LLM)")
            logger.info("   Reason: Multi-device coordination or activity-based")
        logger.info("=" * 80)
        
        # Stage 3: Dialogue Management (with context)
        logger.info("--- STAGE 3: Dialogue Management ---")
        dialogue_start = time.time()
        dialogue_response = self.dialogue_manager.run(intent, available_context=early_context)
        dialogue_duration = time.time() - dialogue_start
        
        needs_clarification = dialogue_response.metadata.get("needs_clarification", False)
        logger.info(
            "DIALOGUE CHECK | duration=%.3fs | needs_clarification=%s",
            dialogue_duration,
            needs_clarification
        )
        
        if needs_clarification:
            prompts = dialogue_response.metadata.get("clarification_prompts", [])
            logger.warning("CLARIFICATION REQUIRED | prompts=%s", prompts)
            return self._clarification_plan(command, prompts)
        
        # Stage 4: Context Fusion (detailed for room)
        logger.info("--- STAGE 4: Context Fusion (Detailed) ---")
        context_start = time.time()
        context_response = self.context_agent.run(intent.room)
        context_duration = time.time() - context_start
        context = context_response.data if context_response.success else {}
        
        # Merge with early context
        context.update(early_context)
        
        logger.info(
            "CONTEXT GATHERED | duration=%.3fs | rooms=%d | room_devices=%d",
            context_duration,
            len(context.get("all_rooms", [])),
            len(context.get("room_devices", []))
        )
        
        # Stage 5: Command Handling
        logger.info("--- STAGE 5: Command Handling (%s) ---", intent.intent_type.upper())
        handler_start = time.time()
        
        if intent.intent_type == "explicit":
            plan = self._handle_explicit(intent, context)
        elif intent.intent_type == "implicit":
            plan = self._handle_implicit(intent, context)
        else:
            plan = self._handle_ambiguous(intent, context)
        
        handler_duration = time.time() - handler_start
        logger.info(
            "HANDLER COMPLETE | duration=%.3fs | items_found=%d | similarity=%.3f",
            handler_duration,
            len(plan.items),
            plan.similarity or 0.0
        )
        
        # Stage 6: Evaluation
        logger.info("--- STAGE 6: Evaluation ---")
        eval_start = time.time()
        evaluation = self.evaluation_agent.run(plan.items, original_command=command)
        eval_duration = time.time() - eval_start
        
        logger.info(
            "EVALUATION COMPLETE | duration=%.3fs | success=%s | avg_priority=%.2f",
            eval_duration,
            evaluation.success,
            evaluation.metadata.get("avg_priority", 0.0)
        )
        
        plan.reasoning += f" | Evaluation: {evaluation.reasoning}"
        
        # Stage 7: Experience Logging
        logger.info("--- STAGE 7: Experience Logging ---")
        exp_start = time.time()
        self.experience_agent.run(
            command=command,
            plan={"items": plan.items, "scenario": plan.scenario},
            evaluation_metadata=evaluation.metadata,
            success=evaluation.success,
        )
        exp_duration = time.time() - exp_start
        logger.info("EXPERIENCE LOGGED | duration=%.3fs", exp_duration)
        
        # Pipeline Summary
        total_duration = time.time() - pipeline_start
        logger.info("=" * 80)
        logger.info(
            "PIPELINE COMPLETE | total_duration=%.3fs | breakdown: early_ctx=%.3fs, intent=%.3fs, dialogue=%.3fs, context=%.3fs, handler=%.3fs, eval=%.3fs, exp=%.3fs",
            total_duration,
            early_context_duration,
            intent_duration,
            dialogue_duration,
            context_duration,
            handler_duration,
            eval_duration,
            exp_duration
        )
        logger.info("RESULT | command_type=%s | items=%d | scenario=%s", 
                   plan.command_type, len(plan.items), plan.scenario)
        logger.info("=" * 80)
        
        return plan

    def _clarification_plan(self, command: str, prompts: List[str]) -> ActionPlan:
        items = [{"type": "clarification_prompt", "message": prompt} for prompt in prompts]
        return ActionPlan(
            command=command,
            command_type="clarification",
            reasoning="Clarification required before proceeding",
            items=items,
        )
    
    def _rank_candidates_by_confidence(
        self, 
        candidates: List[Dict[str, Any]],
        query: str,
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Rank candidates by confidence score with multi-source fusion.
        Combines scores from different retrieval methods.
        
        Args:
            candidates: List of device candidates from various methods
            query: Original query for context
            max_results: Maximum number of results to return
        
        Returns:
            Ranked list of candidates with combined confidence scores
        """
        if not candidates:
            return []
        
        # Normalize scores from different sources
        for candidate in candidates:
            # Get base score
            base_score = candidate.get('score', 0.0)
            source = candidate.get('source', 'unknown')
            
            # Source-specific score normalization
            if source == 'vector':
                # Vector scores are usually 0.0-1.0
                normalized_score = base_score
            elif source == 'fuzzy':
                # Fuzzy scores can be negative (cross-encoder style)
                # Normalize to 0-1 range
                if base_score < 0:
                    normalized_score = 1.0 / (1.0 + abs(base_score))  # Convert negative to 0-1
                else:
                    normalized_score = min(base_score, 1.0)
            elif source == 'graph':
                # Graph traversal gets fixed score
                normalized_score = 0.7
            else:
                normalized_score = base_score
            
            candidate['confidence'] = normalized_score
            candidate['original_score'] = base_score
        
        # Sort by confidence (descending)
        candidates.sort(key=lambda x: x.get('confidence', 0.0), reverse=True)
        
        # Return top N
        return candidates[:max_results]

    def close(self):
        """Close Neo4j driver"""
        self.driver.close()

    # ---------------------------------------------------------------------
    # Pipeline stages
    # ---------------------------------------------------------------------
    def _semantic_rerank_devices(
        self, 
        devices: List[Dict[str, Any]], 
        query: str,
        intent_targets: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Re-rank devices based on semantic context to avoid wrong device types.
        Critical for handling cases like "watch something" → TV not Camera.
        """
        query_lower = query.lower()
        
        # Entertainment context: boost TV/Monitor, penalize Camera
        if any(kw in query_lower for kw in ["watch", "movie", "show", "film", "video", "netflix", "tv", "television"]):
            self.logger.info("RERANK | Detected entertainment context, adjusting scores")
            for device in devices:
                device_type = device.get("node", device).get("type", "").lower()
                if device_type in ["camera"]:
                    device["score"] *= 0.2  # Heavy penalty for camera
                    self.logger.debug("RERANK | Penalized Camera: %.3f → %.3f", 
                                    device["score"]/0.2, device["score"])
                elif device_type in ["television", "smartmonitor", "tv"]:
                    device["score"] *= 1.8  # Boost TV/Monitor
                    self.logger.debug("RERANK | Boosted %s: %.3f → %.3f", 
                                    device_type, device["score"]/1.8, device["score"])
        
        # Security/monitoring context: boost Camera/Sensors
        if any(kw in query_lower for kw in ["monitor", "check", "security", "surveillance", "watch security"]):
            self.logger.info("RERANK | Detected security context, adjusting scores")
            for device in devices:
                device_type = device.get("node", device).get("type", "").lower()
                if device_type in ["camera", "motionsensor"]:
                    device["score"] *= 1.5
                    self.logger.debug("RERANK | Boosted %s: %.3f → %.3f", 
                                    device_type, device["score"]/1.5, device["score"])
        
        # Door context: sensor vs lock disambiguation
        if "door" in query_lower:
            is_sensor_context = any(kw in query_lower for kw in ["sensor", "open", "closed", "check", "status"])
            is_lock_context = any(kw in query_lower for kw in ["lock", "unlock", "secure"])
            
            if is_sensor_context:
                self.logger.info("RERANK | Door sensor context detected")
                for device in devices:
                    device_type = device.get("node", device).get("type", "").lower()
                    if device_type in ["multifunctionalsensor", "doorsensor"]:
                        device["score"] *= 2.0  # Strong boost for sensors
                        self.logger.debug("RERANK | Boosted sensor: %.3f → %.3f", 
                                        device["score"]/2.0, device["score"])
                    elif device_type in ["smartlock"]:
                        device["score"] *= 0.3  # Penalize locks
                        self.logger.debug("RERANK | Penalized lock: %.3f → %.3f", 
                                        device["score"]/0.3, device["score"])
            
            elif is_lock_context:
                self.logger.info("RERANK | Door lock context detected")
                for device in devices:
                    device_type = device.get("node", device).get("type", "").lower()
                    if device_type in ["smartlock"]:
                        device["score"] *= 2.0
                    elif device_type in ["multifunctionalsensor", "doorsensor"]:
                        device["score"] *= 0.3
        
        # Target-specific boosting
        if intent_targets:
            self.logger.info("RERANK | Applying target-specific boosting for: %s", intent_targets)
            for device in devices:
                device_type = device.get("node", device).get("type", "").lower()
                device_name = device.get("node", device).get("name", "").lower()
                for target in intent_targets:
                    target_lower = target.lower()
                    if target_lower in device_type or target_lower in device_name:
                        device["score"] *= 1.3  # Moderate boost for target match
                        self.logger.debug("RERANK | Target match boost for %s", device_type)
        
        # Re-sort by adjusted scores
        devices.sort(key=lambda x: x.get("score", 0.0), reverse=True)
        self.logger.info("RERANK | Final top device: %s (%.3f)", 
                        devices[0].get("node", devices[0]).get("name") if devices else "none",
                        devices[0].get("score", 0.0) if devices else 0.0)
        return devices

    def _handle_explicit(self, intent: IntentGraph, context: Dict[str, Any]) -> ActionPlan:
        """
        Handle explicit commands via MULTI-PATH retrieval:
        - Vector search (semantic similarity)
        - Fuzzy search (typo tolerance)
        - Graph traversal (type-based)
        
        No hard thresholds - returns top candidates with confidence scores
        """
        logger.info("EXPLICIT HANDLER (MULTI-PATH) | query='%s' | room=%s | targets=%s", 
                   intent.normalized_text, intent.room, intent.targets)
        
        # Generate embedding
        embed_start = time.time()
        embedding = self.embedder.generate_query_embedding(intent.normalized_text)
        embed_duration = time.time() - embed_start
        logger.info("EMBEDDING GENERATED | duration=%.3fs | dim=%d", embed_duration, len(embedding))
        
        # MULTI-PATH RETRIEVAL: Get candidates from all methods
        logger.info("EXPLICIT HANDLER | executing multi-path retrieval")
        multipath_start = time.time()
        
        multipath_results = self.get_cypher_agent.multi_path_device_search(
            query_text=intent.normalized_text,
            embedding=embedding,
            room=intent.room,  # Already normalized by Intent Agent
            device_types=intent.targets if intent.targets else None,
            limit_per_method=MAX_CANDIDATES_PER_METHOD
        )
        
        multipath_duration = time.time() - multipath_start
        logger.info("MULTI-PATH RETRIEVAL | duration=%.3fs | hierarchical=%d | vector=%d | fuzzy=%d | graph=%d | total=%d",
                   multipath_duration,
                   len(multipath_results.get('hierarchical', [])),
                   len(multipath_results['vector']),
                   len(multipath_results['fuzzy']),
                   len(multipath_results['graph']),
                   len(multipath_results['all_merged']))
        
        # Get merged candidates
        devices = multipath_results['all_merged']
        
        if not devices:
            logger.warning("EXPLICIT HANDLER | no devices found via multi-path retrieval")
            # Try implicit as fallback (but don't enforce hard threshold)
            logger.info("EXPLICIT HANDLER | attempting implicit fallback")
            return self._handle_implicit(intent, context)
        
        # Apply hybrid re-ranking (rule-based + cross-encoder)
        logger.info("EXPLICIT HANDLER | applying hybrid re-ranking")
        rerank_start = time.time()
        
        if self.reranker:
            devices = self.reranker.rerank(
                query=intent.normalized_text,
                devices=devices,
                intent_targets=intent.targets,
                apply_rules=True,
                apply_cross_encoder=True,
                top_k=MAX_CANDIDATES_PER_METHOD * 2  # Keep more candidates before confidence ranking
            )
        else:
            devices = self._semantic_rerank_devices(devices, intent.normalized_text, intent.targets)
        
        rerank_duration = time.time() - rerank_start
        logger.info("RERANKING COMPLETE | duration=%.3fs | candidates=%d", 
                   rerank_duration, len(devices))
        
        # Confidence-based ranking (replaces hard threshold)
        devices = self._rank_candidates_by_confidence(
            candidates=devices,
            query=intent.normalized_text,
            max_results=MAX_CANDIDATES_PER_METHOD
        )
        
        if not devices:
            logger.warning("EXPLICIT HANDLER | no confident devices after ranking")
            return self._handle_implicit(intent, context)
        
        top_confidence = devices[0].get("confidence", 0.0)
        logger.info("EXPLICIT HANDLER | top_confidence=%.3f | total_candidates=%d", 
                   top_confidence, len(devices))
        
        # Warn if low confidence (but still return results - no hard cutoff)
        if top_confidence < EXPLICIT_LOW_CONFIDENCE:
            logger.warning("EXPLICIT HANDLER | low confidence (%.3f < %.3f) - consider implicit fallback",
                         top_confidence, EXPLICIT_LOW_CONFIDENCE)
            # Still continue with explicit results, but also try implicit
            implicit_plan = self._handle_implicit(intent, context)
            if implicit_plan.items:  # If implicit found something
                logger.info("EXPLICIT HANDLER | merging with implicit results")
                # Could merge here, but for now we'll trust multi-path retrieval
        
        # Filter by target device types (if specified)
        # ENHANCED: Match both device TYPE and device NAME for robustness
        if intent.targets:
            target_types_lower = [t.lower() for t in intent.targets]
            devices_before = len(devices)
            
            # Debug: Log device types before filtering
            logger.info("FILTER_DEBUG | Checking %d devices against targets=%s", len(devices), target_types_lower)
            for idx, d in enumerate(devices):
                node = d.get("node", d)
                device_id = node.get("id") or node.get("device_id")
                device_type = node.get("type") or node.get("device_type")
                device_name = node.get("name") or node.get("device_name")
                logger.info("FILTER_DEBUG [%d] | id=%s | type='%s' | name='%s' | source=%s | has_node=%s",
                           idx, device_id, device_type, device_name,
                           d.get("source", "unknown"), "node" in d)
            
            # Keep devices that match either type OR name
            filtered_devices = []
            for d in devices:
                node = d.get("node", d)
                device_type = (node.get("type") or node.get("device_type") or "").lower()
                device_name = (node.get("name") or node.get("device_name") or "").lower()
                
                # Check all matching conditions
                type_exact_match = device_type in target_types_lower
                name_exact_match = device_name in target_types_lower
                type_contains_match = any(target in device_type for target in target_types_lower)
                name_contains_match = any(target in device_name for target in target_types_lower)
                
                if type_exact_match or name_exact_match or type_contains_match or name_contains_match:
                    filtered_devices.append(d)
                    logger.debug("FILTER_MATCH | device=%s matches (type=%s, name=%s)",
                               node.get("id") or node.get("device_id"),
                               type_exact_match or type_contains_match,
                               name_exact_match or name_contains_match)
                else:
                    logger.debug("FILTER_REJECT | device=%s | type='%s' not in %s",
                               node.get("id") or node.get("device_id"),
                               device_type, target_types_lower)
            
            devices = filtered_devices
            if len(devices) < devices_before:
                logger.info("DEVICE_TYPE_FILTER | filtered %d → %d devices (targets=%s)",
                           devices_before, len(devices), intent.targets)
            else:
                logger.info("DEVICE_TYPE_FILTER | all %d devices match targets=%s",
                           len(devices), intent.targets)
        
        # Build action plan
        logger.info("EXPLICIT HANDLER | building action plan for %d devices", len(devices))
        items = []
        for i, record in enumerate(devices):
            node = record.get("node", record)
            action = self._infer_action(intent.normalized_text)
            item = {
                "device_id": node.get("id") or node.get("device_id"),
                "device_name": node.get("name") or node.get("device_name"),
                "device_type": node.get("type") or node.get("device_type"),
                "room": node.get("room_name"),
                "suggested_action": action,
                "confidence": record.get("confidence", 0.0),
                "source": record.get("source", "unknown"),
                "score": record.get("score", 0.0)
            }
            items.append(item)
            logger.debug("DEVICE %d | id=%s | name=%s | type=%s | confidence=%.3f | source=%s",
                        i+1, item["device_id"], item["device_name"], 
                        item["device_type"], item["confidence"], item["source"])
        
        reasoning = f"Multi-path retrieval (vector+fuzzy+graph) found {len(items)} candidates. Top confidence: {top_confidence:.3f}"
        logger.info("EXPLICIT HANDLER | returning %d items", len(items))
        
        return ActionPlan(
            command=intent.original_text,
            command_type="explicit",
            reasoning=reasoning,
            items=items,
            similarity=top_confidence
        )

    def _handle_implicit(self, intent: IntentGraph, context: Dict[str, Any]) -> ActionPlan:
        """
        Handle implicit commands via capability search with MULTI-HOP traversal:
        - Capability synonym mapping (for known phrases like "brighter" → "SwitchLevel")
        - Vector search for capability
        - Fuzzy search for capability (typo tolerance)
        - Multi-hop: Capability → Similar Capabilities → Devices
        
        No hard thresholds - returns all found devices with confidence scores
        """
        logger.info("IMPLICIT HANDLER (MULTI-HOP) | query='%s' | room=%s", 
                   intent.normalized_text, intent.room)
        
        capability_name = None
        capability_score = 0.0
        
        # STEP 1: Check capability synonym map (fast, deterministic boost)
        from agents.intent_agent import CAPABILITY_SYNONYM_MAP
        query_lower = intent.normalized_text.lower()
        
        for synonym_pattern, capability in CAPABILITY_SYNONYM_MAP.items():
            keywords = synonym_pattern.split('|')
            if any(keyword in query_lower for keyword in keywords):
                capability_name = capability
                capability_score = 0.85  # High confidence for synonym match
                logger.info("CAPABILITY MATCHED (synonym) | pattern='%s' → capability=%s | score=%.3f",
                           synonym_pattern, capability_name, capability_score)
                break
        
        # STEP 2: If no synonym match, try vector search for capability
        if not capability_name:
            logger.info("IMPLICIT HANDLER | searching for capability (vector)")
            embed_start = time.time()
            embedding = self.embedder.generate_query_embedding(intent.normalized_text)
            embed_duration = time.time() - embed_start
            logger.info("EMBEDDING GENERATED | duration=%.3fs", embed_duration)
            
            search_start = time.time()
            capability = self.get_cypher_agent.vector_search_capability(embedding)
            search_duration = time.time() - search_start
            
            if capability:
                capability_name = capability["name"]
                capability_score = capability.get("score", 0.0)
                logger.info("CAPABILITY MATCHED (vector) | duration=%.3fs | capability=%s | score=%.3f",
                           search_duration, capability_name, capability_score)
            else:
                logger.warning("IMPLICIT HANDLER | no capability matched via vector search")
        
        # If low confidence or no match, try fuzzy search
        if not capability or capability_score < IMPLICIT_LOW_CONFIDENCE:
            logger.info("IMPLICIT HANDLER | trying fuzzy capability search")
            try:
                # Extract key terms from query for fuzzy search
                query_terms = intent.normalized_text.lower().split()
                capability_keywords = ["temperature", "light", "lock", "motion", "humidity", "energy"]
                
                for term in query_terms:
                    for keyword in capability_keywords:
                        if term in keyword or keyword in term:
                            # Try fuzzy search with this keyword
                            fuzzy_devices = self.get_cypher_agent.devices_for_capability(term, intent.room)
                            if fuzzy_devices:
                                logger.info("IMPLICIT HANDLER | fuzzy capability match: %s", term)
                                capability_name = fuzzy_devices[0].get("matched_capability", term)
                                capability_score = fuzzy_devices[0].get("relevance_score", 0.6)
                                break
                    if capability_name:
                        break
            except Exception as e:
                logger.debug("IMPLICIT HANDLER | fuzzy capability search failed: %s", e)
        
        if not capability_name:
            logger.warning("IMPLICIT HANDLER | no capability found, escalating to ambiguous")
            return self._handle_ambiguous(intent, context)
        
        # MULTI-HOP: Get devices with this capability AND similar capabilities
        logger.info("IMPLICIT HANDLER | multi-hop traversal for capability '%s'", capability_name)
        device_start = time.time()
        
        devices = self.get_cypher_agent.devices_by_capability_chain(
            capability=capability_name,
            room=intent.room,
            include_similar_capabilities=True  # Enable multi-hop
        )
        
        device_duration = time.time() - device_start
        
        if not devices:
            logger.warning("IMPLICIT HANDLER | no devices found for capability '%s', trying ambiguous",
                         capability_name)
            return self._handle_ambiguous(intent, context)
        
        logger.info("DEVICES FOUND (multi-hop) | duration=%.3fs | count=%d | direct=%d | similar=%d",
                   device_duration,
                   len(devices),
                   len([d for d in devices if d.get('match_type') == 'direct']),
                   len([d for d in devices if d.get('match_type') == 'similar_capability']))
        
        # Build items with confidence scores
        items = []
        for d in devices:
            # Adjust confidence based on match type
            match_type = d.get("match_type", "direct")
            base_confidence = d.get("relevance", 1.0) * capability_score
            
            item = {
                "device_id": d["device_id"],
                "device_name": d["device_name"],
                "device_type": d["device_type"],
                "room": d["room_name"],
                "capability": d.get("matched_capability", capability_name),
                "match_type": match_type,
                "confidence": base_confidence,
                "score": capability_score
            }
            items.append(item)
            logger.debug("DEVICE | id=%s | name=%s | capability=%s | match_type=%s | confidence=%.3f",
                        item["device_id"], item["device_name"], 
                        item["capability"], match_type, base_confidence)
        
        # Sort by confidence
        items.sort(key=lambda x: x.get("confidence", 0.0), reverse=True)
        
        # Limit to top candidates
        items = items[:MAX_CANDIDATES_PER_METHOD]
        
        reasoning = f"Multi-hop capability search: '{capability_name}' (confidence: {capability_score:.3f}). Found {len(items)} devices."
        logger.info("IMPLICIT HANDLER | returning %d items", len(items))
        
        return ActionPlan(
            command=intent.original_text,
            command_type="implicit",
            reasoning=reasoning,
            items=items,
            similarity=capability_score
        )

    def _handle_ambiguous(self, intent: IntentGraph, context: Dict[str, Any]) -> ActionPlan:
        """
        Handle ambiguous commands via enhanced scenario search:
        - Vector search for scenarios
        - Fuzzy search for scenario names
        - Multi-hop: Scenario → Requirements → Devices
        - Fallback: LLM-based scenario composition if no match
        
        No hard cutoff - returns best available plan
        """
        logger.info("AMBIGUOUS HANDLER (ENHANCED) | query='%s' | room=%s", 
                   intent.normalized_text, intent.room)
        
        # Try scenario agent first (uses vector + LLM)
        scenario_start = time.time()
        scenario_response = self.scenario_agent.run(
            intent.normalized_text, 
            intent.room, 
            graph_context=context
        )
        scenario_duration = time.time() - scenario_start
        
        scenario_name = None
        scenario_score = 0.0
        
        if scenario_response.success:
            scenario = scenario_response.data
            scenario_name = scenario["name"]
            scenario_score = scenario_response.metadata.get("score", 0.0)
            logger.info("SCENARIO MATCHED (agent) | duration=%.3fs | name=%s | score=%.3f",
                       scenario_duration, scenario_name, scenario_score)
        else:
            logger.warning("AMBIGUOUS HANDLER | scenario agent failed: %s", 
                         scenario_response.reasoning)
        
        # If no scenario or low confidence, try fuzzy scenario name search
        if not scenario_name or scenario_score < 0.5:
            logger.info("AMBIGUOUS HANDLER | trying fuzzy scenario search")
            try:
                # Generate embedding for scenario search
                embedding = self.embedder.generate_query_embedding(intent.normalized_text)
                fuzzy_scenario = self.get_cypher_agent.vector_search_scenario(embedding)
                
                if fuzzy_scenario and fuzzy_scenario.get("score", 0) > scenario_score:
                    scenario_name = fuzzy_scenario["name"]
                    scenario_score = fuzzy_scenario["score"]
                    logger.info("AMBIGUOUS HANDLER | fuzzy scenario matched: %s (%.3f)",
                               scenario_name, scenario_score)
            except Exception as e:
                logger.debug("AMBIGUOUS HANDLER | fuzzy scenario search failed: %s", e)
        
        if not scenario_name:
            logger.warning("AMBIGUOUS HANDLER | no scenario matched, returning empty plan")
            return self._no_match_plan(
                intent, 
                "No matching scenario found. Consider adding more scenarios to the graph."
            )
        
        # NEW: Check if scenario has LLM-composed device_actions
        # The scenario agent stores them as "actions" in the response data
        device_actions = []
        if scenario_response.success:
            device_actions = scenario_response.data.get("device_actions", [])
            if not device_actions:
                # Fallback: check for "actions" key (scenario agent uses this)
                device_actions = scenario_response.data.get("actions", [])
        
        logger.info("AMBIGUOUS HANDLER | scenario_response.data keys: %s", 
                   list(scenario_response.data.keys()) if scenario_response.success else "none")
        
        if device_actions:
            # LLM-composed scenario with explicit device_actions
            logger.info("AMBIGUOUS HANDLER | using LLM-composed device_actions (%d actions)", 
                       len(device_actions))
            
            items = []
            for action_spec in device_actions:
                device_type = action_spec.get("device_type")
                action = action_spec.get("action", "check_status")
                priority = action_spec.get("priority", 5)
                reasoning = action_spec.get("reasoning", "Part of composed scenario")
                
                logger.info("AMBIGUOUS HANDLER | searching for %s in room=%s", 
                           device_type, intent.room)
                
                # Generate embedding for device search
                embed_start = time.time()
                query_embedding = self.embedder.generate_query_embedding(
                    f"{device_type} in {intent.room or 'house'}"
                )
                embed_duration = time.time() - embed_start
                
                # Use multi-path search to find matching devices
                search_start = time.time()
                search_results = self.get_cypher_agent.multi_path_device_search(
                    query_text=device_type,
                    embedding=query_embedding,
                    room=intent.room,
                    device_types=[device_type],
                    limit_per_method=5
                )
                devices = search_results['all_merged']
                search_duration = time.time() - search_start
                
                logger.info("AMBIGUOUS HANDLER | found %d %s devices in %.3fs", 
                           len(devices), device_type, search_duration)
                
                if not devices:
                    logger.warning("AMBIGUOUS HANDLER | no %s found in room=%s", 
                                 device_type, intent.room)
                    continue
                
                # Add each found device as an item
                for device in devices:
                    device_node = device.get('node', device)
                    item = {
                        "device_id": device_node.get("device_id") or device_node.get("id"),
                        "device_name": device_node.get("device_name") or device_node.get("name"),
                        "device_type": device_node.get("device_type") or device_node.get("type"),
                        "room": device_node.get("room_name"),
                        "action": action,
                        "priority": priority,
                        "reason": reasoning,
                        "confidence": scenario_score * device.get("score", 0.9),
                        "scenario_match_score": scenario_score,
                        "source": "llm_composed_scenario"
                    }
                    items.append(item)
                    logger.info("AMBIGUOUS HANDLER | ✅ matched device: %s (%s) in %s", 
                               item["device_name"], item["device_type"], item["room"])
            
            if items:
                items.sort(key=lambda x: x.get("priority", 999))
                reasoning = f"LLM-composed scenario '{scenario_name}' with {len(items)} devices"
                logger.info("AMBIGUOUS HANDLER | returning %d items from LLM-composed scenario", 
                           len(items))
                return ActionPlan(
                    command=intent.original_text,
                    command_type="ambiguous",
                    reasoning=reasoning,
                    items=items,
                    similarity=scenario_score,
                    scenario=scenario_name
                )
            else:
                logger.warning("AMBIGUOUS HANDLER | LLM composed scenario but no devices found")
                return self._no_match_plan(
                    intent, 
                    f"Scenario '{scenario_name}' composed but no matching devices found in {intent.room or 'any room'}."
                )
        
        # FALLBACK: Try graph-based scenario lookup (pre-existing scenarios with REQUIRES relationships)
        logger.info("AMBIGUOUS HANDLER | no device_actions in LLM response, trying graph-based scenario lookup")
        logger.info("AMBIGUOUS HANDLER | fetching requirements (scenario=%s, room=%s)",
                   scenario_name, intent.room)
        req_start = time.time()
        requirements = self.get_cypher_agent.scenario_requirements(scenario_name, intent.room)
        req_duration = time.time() - req_start
        
        if not requirements:
            logger.warning("AMBIGUOUS HANDLER | no requirements for scenario '%s'", scenario_name)
            # Try without room filter
            logger.info("AMBIGUOUS HANDLER | retrying without room filter")
            requirements = self.get_cypher_agent.scenario_requirements(scenario_name, None)
        
        if not requirements:
            logger.warning("AMBIGUOUS HANDLER | still no requirements found")
            return self._no_match_plan(
                intent, 
                f"Scenario '{scenario_name}' matched but no devices configured."
            )
        
        logger.info("REQUIREMENTS FETCHED | duration=%.3fs | count=%d",
                   req_duration, len(requirements))
        
        # Build items with confidence
        items = []
        for req in requirements:
            item = {
                "device_id": req["device_id"],
                "device_name": req["device_name"],
                "device_type": req["device_type"],
                "room": req["room_name"],
                "action": req["action"],
                "priority": req.get("priority", 5),
                "reason": req.get("reasoning", "Part of scenario"),
                "confidence": scenario_score * 0.9,  # Slight discount for scenario indirection
                "scenario_match_score": req.get("scenario_match_score", scenario_score)
            }
            items.append(item)
            logger.debug("REQUIREMENT | device=%s | action=%s | priority=%d | confidence=%.3f",
                       item["device_name"], item["action"], 
                       item["priority"], item["confidence"])
        
        # Sort by priority (ascending - lower = more important)
        items.sort(key=lambda x: x.get("priority", 999))
        
        reasoning = f"Scenario '{scenario_name}' matched (confidence: {scenario_score:.3f}). {len(items)} device actions planned."
        logger.info("AMBIGUOUS HANDLER | returning %d items", len(items))
        
        return ActionPlan(
            command=intent.original_text,
            command_type="ambiguous",
            reasoning=reasoning,
            items=items,
            similarity=scenario_score,
            scenario=scenario_name
        )

    # ---------------------------------------------------------------------
    # Helper methods
    # ---------------------------------------------------------------------
    def _load_rooms(self) -> List[str]:
        """Fetch room names from Neo4j"""
        with self.driver.session() as session:
            result = session.run("MATCH (r:Room) RETURN r.name as name")
            return [record["name"] for record in result]

    def _build_device_keyword_map(self) -> Dict[str, str]:
        """Build mapping from keyword → device type for classification heuristics"""
        keyword_map: Dict[str, str] = {}
        with self.driver.session() as session:
            result = session.run("MATCH (d:Device) RETURN DISTINCT d.type AS type")
            for record in result:
                device_type = record["type"]
                enrichment = self.knowledge_agent.enrich_device({
                    "type": device_type,
                    "name": device_type,
                    "room_name": "",
                    "status": "",
                })
                for keyword in enrichment.get("synonyms", [device_type]):
                    keyword_map[keyword.lower()] = device_type

        if not keyword_map:
            defaults = self.knowledge_agent.get_default_device_synonyms()
            for device_type, synonyms in defaults.items():
                for keyword in synonyms:
                    keyword_map[keyword.lower()] = device_type

        return keyword_map

    def _infer_action(self, text: str) -> str:
        """Infer action verb (on/off etc.) from command"""
        lowered = text.lower()
        if "turn on" in lowered or "switch on" in lowered or "power on" in lowered:
            return "turn_on"
        if "turn off" in lowered or "switch off" in lowered or "power off" in lowered:
            return "turn_off"
        if "dim" in lowered:
            return "dim"
        if "brighten" in lowered:
            return "brighten"
        if "set" in lowered:
            # extract number if present
            match = re.search(r"set .*? to (\\d+)", lowered)
            if match:
                return f"set_to_{match.group(1)}"
            return "set"
        return "control"

    def _no_match_plan(
        self,
        intent: Optional[IntentGraph],
        reason: str,
        fallback_command: Optional[str] = None,
    ) -> ActionPlan:
        """Return default plan when nothing matches"""
        command_text = fallback_command or (intent.original_text if intent else "")
        command_type = intent.intent_type if intent else "unknown"
        logger.warning("No match for command '%s': %s", command_text, reason)
        return ActionPlan(
            command=command_text,
            command_type=command_type,
            reasoning=reason,
            items=[]
        )


def run_single_command(command: str) -> ActionPlan:
    """Convenience helper for quick tests"""
    pipeline = CommandPipeline()
    try:
        return pipeline.process_command(command)
    finally:
        pipeline.close()

