#!/usr/bin/env python3
"""
Test script to verify Graphiti service connection
"""

import asyncio
import os
from dotenv import load_dotenv

from graphiti_core import Graphiti

# Load environment variables
load_dotenv()

async def test_connection():
    """Test connection to Neo4j and basic Graphiti operations"""
    try:
        # Get connection parameters from environment or use defaults
        neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        neo4j_user = os.getenv("NEO4J_USER", "neo4j")
        neo4j_password = os.getenv("NEO4J_PASSWORD", "password")
        
        print(f"Connecting to Neo4j at {neo4j_uri}...")
        
        # Initialize Graphiti
        graphiti = Graphiti(neo4j_uri, neo4j_user, neo4j_password)
        
        # Build indices and constraints
        await graphiti.build_indices_and_constraints()
        print("[SUCCESS] Graphiti initialized successfully")
        
        # Test adding an episode
        episode = await graphiti.add_episode(
            name="Test Episode",
            episode_body="This is a test episode for verifying Graphiti connection",
            source="test_script",
            source_description="Connection test script",
            episode_type="text"
        )
        print(f"[SUCCESS] Episode added successfully with UUID: {episode.uuid}")
        
        # Test searching
        results = await graphiti.search(query="test episode", num_results=5)
        print(f"[SUCCESS] Search returned {len(results)} results")
        
        # Close connection
        await graphiti.close()
        print("[SUCCESS] Connection closed successfully")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Error: {str(e)}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_connection())
    if success:
        print("\n[SUCCESS] All tests passed!")
    else:
        print("\n[FAILURE] Tests failed!")
        exit(1)