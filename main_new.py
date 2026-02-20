"""
Main orchestration script for Knowledge Graph Ingestion Pipeline - Refactored
Uses catalog-based enrichment pipeline
"""
import logging
import sys
from pathlib import Path
import argparse
from datetime import datetime
import time

from config import (
    NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD,
    HOUSE_CONTEXT_FILE, DEVICE_CATALOG_FILE,
    LOG_LEVEL, LOG_FILE
)
from neo4j_ingestion_new import Neo4jIngestionPipeline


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
    
    # Check input files exist
    if not Path(HOUSE_CONTEXT_FILE).exists():
        errors.append(f"House context file not found: {HOUSE_CONTEXT_FILE}")
    if not Path(DEVICE_CATALOG_FILE).exists():
        errors.append(f"Device catalog file not found: {DEVICE_CATALOG_FILE}")
    
    if errors:
        for error in errors:
            logging.error(f"Configuration error: {error}")
        return False
    
    return True


def main():
    """Main ingestion pipeline execution"""
    # Setup logging
    setup_logging(LOG_FILE, LOG_LEVEL)
    logger = logging.getLogger(__name__)
    
    logger.info("="*70)
    logger.info("Knowledge Graph Ingestion Pipeline - Catalog-Based")
    logger.info(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("="*70)
    
    # Validate configuration
    if not validate_config():
        logger.error("Configuration validation failed. Exiting.")
        sys.exit(1)
    
    logger.info(f"House Context: {HOUSE_CONTEXT_FILE}")
    logger.info(f"Device Catalog: {DEVICE_CATALOG_FILE}")
    logger.info(f"Neo4j URI: {NEO4J_URI}")
    logger.info("="*70)
    
    try:
        start_time = time.time()
        
        # Initialize pipeline
        pipeline = Neo4jIngestionPipeline(
            uri=NEO4J_URI,
            user=NEO4J_USER,
            password=NEO4J_PASSWORD
        )
        
        try:
            # Run full ingestion
            pipeline.run_full_ingestion(
                house_context_path=HOUSE_CONTEXT_FILE,
                catalog_path=DEVICE_CATALOG_FILE
            )
            
            duration = time.time() - start_time
            
            logger.info("\n" + "="*70)
            logger.info("INGESTION SUCCESSFUL!")
            logger.info("="*70)
            logger.info(f"Total Duration: {duration:.2f} seconds")
            logger.info(f"\nYou can now query your knowledge graph at: {NEO4J_URI}")
            
            # Get final statistics
            stats = pipeline.get_graph_statistics()
            
            logger.info("\nFinal Graph Statistics:")
            for key, value in sorted(stats.items()):
                logger.info(f"  {key}: {value}")
            
            # Save statistics to file
            stats_file = f"ingestion_stats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(stats_file, 'w') as f:
                f.write(f"Knowledge Graph Ingestion Statistics\n")
                f.write(f"{'='*50}\n\n")
                f.write(f"House Context File: {HOUSE_CONTEXT_FILE}\n")
                f.write(f"Device Catalog File: {DEVICE_CATALOG_FILE}\n")
                f.write(f"Ingestion Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Duration: {duration:.2f} seconds\n\n")
                f.write(f"Graph Statistics:\n")
                f.write(f"{'='*50}\n")
                for key, value in sorted(stats.items()):
                    f.write(f"{key}: {value}\n")
            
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
        description="Knowledge Graph Ingestion Pipeline - Catalog-Based Architecture"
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
    
    sys.exit(main())

