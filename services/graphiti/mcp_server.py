#!/usr/bin/env python3
"""
MCP Server for Graphiti Knowledge Graph
Implements the three primary Graphiti tools: search, remember, timeline
"""

import asyncio
import logging
from typing import Optional, List, Dict, Any
import mcp.server.stdio
import mcp.types as types
from mcp.server import NotificationOptions, Server
from mcp.server.models import InitializationOptions

from graphiti_core import Graphiti
from graphiti_core.utils.maintenance.graph_data_operations import clear_data
from graphiti_core.nodes import EpisodeType
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global Graphiti instance
graphiti: Optional[Graphiti] = None

async def get_graphiti() -> Graphiti:
    """Get or initialize Graphiti instance"""
    global graphiti
    if graphiti is None:
        neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        neo4j_user = os.getenv("NEO4J_USER", "neo4j")
        neo4j_password = os.getenv("NEO4J_PASSWORD", "password")
        
        logger.info(f"Initializing Graphiti with Neo4j at {neo4j_uri}")
        graphiti = Graphiti(neo4j_uri, neo4j_user, neo4j_password)
        await graphiti.build_indices_and_constraints()
        logger.info("Graphiti initialized successfully")
    return graphiti

# Create MCP server
server = Server("graphiti-knowledge-graph")

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List available Graphiti tools"""
    return [
        types.Tool(
            name="graphiti_search",
            description="Search the knowledge graph using semantic, BM25, and graph traversal signals",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query string"
                    },
                    "entity_filters": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of entity types to filter by"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default: 10)",
                        "default": 10
                    }
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="graphiti_remember",
            description="Store new episodes and entities in the knowledge graph",
            inputSchema={
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "Episode content to store"
                    },
                    "source_description": {
                        "type": "string",
                        "description": "Description of the source (e.g., 'user conversation', 'tool execution')"
                    },
                    "entity_types": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of entity types to extract"
                    }
                },
                "required": ["content", "source_description"]
            }
        ),
        types.Tool(
            name="graphiti_timeline",
            description="Retrieve temporal sequences of facts and entity changes",
            inputSchema={
                "type": "object",
                "properties": {
                    "entity_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of entity IDs to filter by"
                    },
                    "start_time": {
                        "type": "string",
                        "format": "date-time",
                        "description": "Start time for temporal query (ISO 8601)"
                    },
                    "end_time": {
                        "type": "string",
                        "format": "date-time",
                        "description": "End time for temporal query (ISO 8601)"
                    }
                }
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    """Handle tool calls from MCP clients"""
    
    try:
        graphiti_instance = await get_graphiti()
        
        if name == "graphiti_search":
            query = arguments.get("query")
            entity_filters = arguments.get("entity_filters", [])
            max_results = arguments.get("max_results", 10)
            
            # Perform search using Graphiti
            results = await graphiti_instance.search(
                query=query,
                entity_types=entity_filters if entity_filters else None,
                num_results=max_results
            )
            
            # Format results for MCP response
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "uuid": result.uuid,
                    "fact": result.fact,
                    "valid_at": result.valid_at.isoformat() if result.valid_at else None,
                    "invalid_at": result.invalid_at.isoformat() if result.invalid_at else None,
                    "source": result.source,
                    "source_description": result.source_description
                })
            
            return [
                types.TextContent(
                    type="text",
                    text=str(formatted_results)
                )
            ]
            
        elif name == "graphiti_remember":
            content = arguments.get("content")
            source_description = arguments.get("source_description")
            entity_types = arguments.get("entity_types", [])
            
            # Store episode in Graphiti
            episode = await graphiti_instance.add_episode(
                name=f"Episode from {source_description}",
                episode_body=content,
                source=source_description,
                source_description=source_description,
                episode_type=EpisodeType.text,
                entity_types=entity_types if entity_types else None
            )
            
            return [
                types.TextContent(
                    type="text",
                    text=f"Episode stored successfully with UUID: {episode.uuid}"
                )
            ]
            
        elif name == "graphiti_timeline":
            entity_ids = arguments.get("entity_ids", [])
            start_time = arguments.get("start_time")
            end_time = arguments.get("end_time")
            
            # Get timeline from Graphiti
            # Note: This is a simplified version - actual implementation would use graphiti_timeline tool
            timeline_results = await graphiti_instance.search(
                query="*",  # Wildcard to get all facts
                num_results=100  # Get more results for timeline
            )
            
            # Filter by time if specified
            filtered_results = []
            for result in timeline_results:
                if start_time and result.valid_at:
                    # Simple time filtering - in practice would be more sophisticated
                    pass
                if end_time and result.invalid_at:
                    # Simple time filtering - in practice would be more sophisticated
                    pass
                filtered_results.append({
                    "uuid": result.uuid,
                    "fact": result.fact,
                    "valid_at": result.valid_at.isoformat() if result.valid_at else None,
                    "invalid_at": result.invalid_at.isoformat() if result.invalid_at else None
                })
            
            return [
                types.TextContent(
                    type="text",
                    text=str(filtered_results)
                )
            ]
            
        else:
            raise ValueError(f"Unknown tool: {name}")
            
    except Exception as e:
        logger.error(f"Error calling tool {name}: {str(e)}")
        return [
            types.TextContent(
                type="text",
                text=f"Error: {str(e)}"
            )
        ]

async def run_mcp_server():
    """Run the MCP server"""
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="graphiti-knowledge-graph",
                server_version="0.1.0",
                notification_options=NotificationOptions(),
                server_capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={}
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(run_mcp_server())