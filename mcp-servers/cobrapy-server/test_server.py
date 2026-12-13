#!/usr/bin/env python3
"""
Test script for COBRApy MCP Server
Demonstrates all endpoints with example requests

Author: Atul B Raj
Date: 2026-01-28
"""

import requests
import json
import time
import sys

BASE_URL = "http://localhost:5001"

def print_response(title, response):
    """Pretty print API response"""
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")
    print(f"Status: {response.status_code}")
    try:
        print(json.dumps(response.json(), indent=2))
    except ValueError:
        print(response.text)

def test_server():
    """Run through all server endpoints and assert expected responses."""
    
    print("COBRApy MCP Server Test Suite")
    print("="*60)
    
    # 1. Health check
    print("\n[1/8] Testing health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print_response("Health Check", response)
        assert response.status_code == 200
        health_data = response.json()
        assert health_data["status"] == "healthy"
        assert health_data["service"] == "cobrapy-mcp"
    except requests.exceptions.ConnectionError as exc:
        print(f"ERROR: COBRApy MCP server is not running at {BASE_URL} ({exc})")
        print("Please start the server first: python server.py")
        sys.exit(1)
    
    # 2. List tools
    print("\n[2/8] Testing tools listing...")
    response = requests.get(f"{BASE_URL}/tools", timeout=10)
    print_response("Available Tools", response)
    assert response.status_code == 200
    tools_data = response.json()
    assert len(tools_data.get("tools", [])) > 0
    
    # 3. Load model
    print("\n[3/8] Testing model loading...")
    response = requests.post(
        f"{BASE_URL}/tools/load_model",
        json={"model_id": "textbook"},
        timeout=30,
    )
    print_response("Load Model", response)
    assert response.status_code == 200
    load_data = response.json()
    assert load_data["success"] is True
    assert load_data["model_id"] == "textbook"
    assert load_data["reactions"] > 0
    
    # 4. Get model stats
    print("\n[4/8] Testing model statistics...")
    response = requests.post(
        f"{BASE_URL}/tools/get_model_stats",
        json={"model_id": "textbook"},
        timeout=10,
    )
    print_response("Model Statistics", response)
    assert response.status_code == 200
    stats_data = response.json()
    assert stats_data["statistics"]["reactions"] > 0
    
    # 5. Optimize model
    print("\n[5/8] Testing FBA optimization...")
    response = requests.post(
        f"{BASE_URL}/tools/optimize_model",
        json={"model_id": "textbook"},
        timeout=30,
    )
    print_response("FBA Optimization", response)
    assert response.status_code == 200
    opt_data = response.json()
    assert opt_data["success"] is True
    assert opt_data["status"] == "optimal"
    assert opt_data["objective_value"] is not None
    
    # 6. Get reaction info
    print("\n[6/8] Testing reaction query...")
    response = requests.post(
        f"{BASE_URL}/tools/get_reaction_info",
        json={"model_id": "textbook", "reaction_id": "PFK"},
        timeout=10,
    )
    print_response("Reaction Info (PFK)", response)
    assert response.status_code == 200
    rxn_data = response.json()
    assert rxn_data["id"] == "PFK"
    assert "bounds" in rxn_data
    
    # 7. Run FVA
    print("\n[7/8] Testing Flux Variability Analysis...")
    response = requests.post(
        f"{BASE_URL}/tools/run_fva",
        json={"model_id": "textbook"},
        timeout=60,
    )
    print_response("FVA Results", response)
    assert response.status_code == 200
    fva_data = response.json()
    assert fva_data["success"] is True
    assert fva_data["reactions_analyzed"] > 0
    assert len(fva_data["results"]) == fva_data["reactions_analyzed"]
    
    # 8. Gene knockout
    print("\n[8/8] Testing gene knockout simulation...")
    response = requests.post(
        f"{BASE_URL}/tools/gene_knockout",
        json={"model_id": "textbook", "gene_id": "b0008"},
        timeout=30,
    )
    print_response("Gene Knockout (b0008)", response)
    assert response.status_code == 200
    ko_data = response.json()
    assert ko_data["success"] is True
    assert ko_data["gene_id"] == "b0008"
    assert "essential" in ko_data
    
    # Summary
    print("\n" + "="*60)
    print("✓ All tests completed successfully!")
    print("="*60)
    print("\nServer is working correctly.")
    print("Check the results above to verify the responses.")

if __name__ == "__main__":
    test_server()
