"""
Main orchestration script for Knowledge Graph Ingestion Pipeline
Parses input data and ingests into Neo4j with embeddings
"""
import logging
import sys
from pathlib import Path
import argparse
from datetime import datetime

from config import (
    NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD,
    GEMINI_API_KEY, INPUT_FILE, LOG_LEVEL, LOG_FILE
)
from parser import HouseContextParser
from neo4j_ingestion import Neo4jIngestionPipeline


def setup_logging(log_file: str = None, level: str = "INFO"):
    """Configure logging for the application"""
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    handlers = [logging.StreamHandler(sys.stdout)]
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=log_format,
        handlers=handlers
    )


def validate_config():
    """Validate required configuration"""
    errors = []
    
    if not NEO4J_URI:
        errors.append("NEO4J_URI not configured")
    if not NEO4J_USER:
        errors.append("NEO4J_USER not configured")
    if not NEO4J_PASSWORD or NEO4J_PASSWORD == "password":
        errors.append("NEO4J_PASSWORD not configured properly")
    
    if errors:
        for error in errors:
            logging.error(f"Configuration error: {error}")
        logging.error("\nPlease create a .env file based on .env.example")
        return False
    
    return True


def main(input_file: str = None, clear_db: bool = True):
    """
    Main ingestion pipeline execution
    
    Args:
        input_file: Path to input file (default from config)
        clear_db: Whether to clear database before ingestion
    """
    # Setup logging
    setup_logging(LOG_FILE, LOG_LEVEL)
    logger = logging.getLogger(__name__)
    
    logger.info("="*70)
    logger.info(f"Knowledge Graph Ingestion Pipeline")
    logger.info(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*70)
    
    # Validate configuration
    if not validate_config():
        logger.error("Configuration validation failed. Exiting.")
        sys.exit(1)
    
    # Determine input file
    if input_file is None:
        input_file = INPUT_FILE
    
    input_path = Path(input_file)
    if not input_path.exists():
        logger.error(f"Input file not found: {input_file}")
        sys.exit(1)
    
    logger.info(f"Input file: {input_file}")
    logger.info(f"Neo4j URI: {NEO4J_URI}")
    logger.info(f"Gemini API configured: {bool(GEMINI_API_KEY)}")
    
    try:
        # Step 1: Parse input data
        logger.info("\n" + "="*70)
        logger.info("STEP 1: Parsing Input Data")
        logger.info("="*70)
        
        parser = HouseContextParser(input_file)
        data = parser.parse()
        
        stats = parser.get_statistics()
        logger.info(f"\nParsing Statistics:")
        logger.info(f"  Rooms: {stats['total_rooms']}")
        logger.info(f"  Devices: {stats['total_devices']}")
        logger.info(f"  Device Types: {stats['unique_device_types']}")
        logger.info(f"  Types: {', '.join(stats['device_types'])}")
        
        # Step 2: Ingest into Neo4j
        logger.info("\n" + "="*70)
        logger.info("STEP 2: Ingesting into Neo4j")
        logger.info("="*70)
        
        pipeline = Neo4jIngestionPipeline(
            uri=NEO4J_URI,
            user=NEO4J_USER,
            password=NEO4J_PASSWORD,
            gemini_api_key=GEMINI_API_KEY if GEMINI_API_KEY else None
        )
        
        try:
            graph_stats = pipeline.run_full_ingestion(data)
            
            logger.info("\n" + "="*70)
            logger.info("INGESTION SUCCESSFUL!")
            logger.info("="*70)
            logger.info(f"\nYou can now query your knowledge graph at: {NEO4J_URI}")
            logger.info(f"Use Neo4j Browser to visualize: http://localhost:7474")
            
            # Save statistics to file
            stats_file = f"ingestion_stats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(stats_file, 'w') as f:
                f.write(f"Knowledge Graph Ingestion Statistics\n")
                f.write(f"{'='*50}\n\n")
                f.write(f"Input File: {input_file}\n")
                f.write(f"Ingestion Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write(f"Nodes:\n")
                for label, count in graph_stats['nodes'].items():
                    f.write(f"  {label}: {count}\n")
                f.write(f"\nRelationships:\n")
                for rel_type, count in graph_stats['relationships'].items():
                    f.write(f"  {rel_type}: {count}\n")
                f.write(f"\nTotal Nodes: {graph_stats['total_nodes']}\n")
                f.write(f"Total Relationships: {graph_stats['total_relationships']}\n")
            
            logger.info(f"\nStatistics saved to: {stats_file}")
            
        finally:
            pipeline.close()
        
        logger.info("\n" + "="*70)
        logger.info("Pipeline completed successfully!")
        logger.info("="*70)
        
        return 0
        
    except Exception as e:
        logger.error(f"\n{'='*70}")
        logger.error(f"INGESTION FAILED!")
        logger.error(f"{'='*70}")
        logger.error(f"Error: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Knowledge Graph Ingestion Pipeline for Smart Home Devices"
    )
    parser.add_argument(
        '--input',
        type=str,
        help='Path to input file (default: from config.py)'
    )
    parser.add_argument(
        '--no-clear',
        action='store_true',
        help='Do not clear database before ingestion'
    )
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Logging level'
    )
    
    args = parser.parse_args()
    
    # Override log level if specified
    if args.log_level:
        import config
        config.LOG_LEVEL = args.log_level
    
    sys.exit(main(
        input_file=args.input,
        clear_db=not args.no_clear
    ))

