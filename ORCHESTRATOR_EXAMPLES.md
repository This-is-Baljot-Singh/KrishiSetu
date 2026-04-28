# MasterOrchestrator Usage Examples

## Quick Start

### 1. Basic Decomposition

```python
import asyncio
from app.agents import MasterOrchestrator, MemoryIsolationStrategy

async def main():
    # Initialize orchestrator with Context Drop strategy
    orchestrator = MasterOrchestrator(
        project_id="krishisetu-dev",
        memory_isolation=MemoryIsolationStrategy.IMMEDIATE  # TTFT optimized
    )
    
    # Define delivery goal
    delivery_goal = {
        "goal": "Deliver 5 tons of fresh tomatoes from Belgaum Farmer Cooperative to Bangalore Regional Hub",
        "source_location": "belgaum_farm_01",
        "destination_location": "bangalore_hub_01",
        "product_quantity": 5.0,
        "constraints": {
            "temperature_range": "4-8°C",
            "deadline": "2024-12-25T18:00:00Z",
            "product_type": "produce",
            "regulatory_standards": ["FSSAI", "Cold Chain Guidelines"]
        },
        "resources": {
            "vehicles": 2,
            "crew_size": 4,
            "backup_vehicles": 1
        }
    }
    
    # Decompose into subtasks
    result = await orchestrator.process(delivery_goal)
    
    if result["status"] == "success":
        decomposition = result["decomposition"]
        print(f"✅ Orchestration ID: {result['orchestration_id']}")
        print(f"📋 Subtasks: {len(decomposition['subtasks'])}")
        print(f"⏱️  Total Duration: {decomposition['estimated_duration_minutes']} minutes")
        print(f"🧊 Temperature: {decomposition['temperature']}")
        print(f"💾 Memory Isolation: {result['memory_isolation']}")
    else:
        print(f"❌ Error: {result['error']}")

# Run
asyncio.run(main())
```

### 2. Using FastAPI Endpoint

```bash
# Decompose delivery goal via REST API
curl -X POST http://localhost:8000/api/v1/orchestration/decompose \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Deliver 5 tons of fresh tomatoes from Belgaum to Bangalore",
    "source_location": "belgaum_farm_01",
    "destination_location": "bangalore_hub_01",
    "product_quantity": 5.0,
    "constraints": {
      "temperature_range": "4-8°C",
      "deadline": "2024-12-25T18:00:00Z",
      "product_type": "produce"
    },
    "resources": {
      "vehicles": 2,
      "crew_size": 4
    }
  }' | jq .
```

### 3. Handling Contingency Events

```python
import asyncio
from app.agents import MasterOrchestrator

async def handle_emergency():
    orchestrator = MasterOrchestrator()
    
    # Simulate temperature excursion
    contingency = {
        "type": "temperature_excursion",
        "severity": "high",
        "current_temp": 12,  # Above acceptable 8°C
        "acceptable_range": "4-8°C",
        "location": "highway_km_50",
        "time_of_detection": "2024-12-25T14:35:00Z"
    }
    
    # Get remediation actions
    response = await orchestrator.handle_contingency(
        orchestration_id="orch_a1b2c3d4e5f6",
        contingency_event=contingency
    )
    
    print(f"Action: {response['action']}")
    print(f"Severity: {response['severity']}")

# Run
asyncio.run(handle_emergency())
```

```bash
# Via API
curl -X POST http://localhost:8000/api/v1/orchestration/contingency \
  -H "Content-Type: application/json" \
  -d '{
    "orchestration_id": "orch_a1b2c3d4e5f6",
    "event_type": "temperature_excursion",
    "severity": "high",
    "details": {
      "current_temp": 12,
      "acceptable_range": "4-8°C",
      "location": "highway_km_50"
    }
  }' | jq .
```

## Advanced Examples

### 1. Custom Memory Isolation

```python
from app.agents import MasterOrchestrator, MemoryIsolationStrategy

# Option 1: IMMEDIATE (Context Drop - Default, TTFT optimized)
orchestrator_fast = MasterOrchestrator(
    memory_isolation=MemoryIsolationStrategy.IMMEDIATE
)
# Only immediate task context sent to model (~300 tokens, ~500ms)

# Option 2: FULL (Complete context)
orchestrator_full = MasterOrchestrator(
    memory_isolation=MemoryIsolationStrategy.FULL
)
# All history sent to model (~5000 tokens, ~2000ms)

# Option 3: NONE (Stateless)
orchestrator_stateless = MasterOrchestrator(
    memory_isolation=MemoryIsolationStrategy.NONE
)
# Zero context, pure stateless processing
```

### 2. Memory Management

```python
from app.agents import MasterOrchestrator

orchestrator = MasterOrchestrator()

# Add message to memory (include in context)
orchestrator.add_to_memory(
    role="user",
    content="Deliver tomatoes with 4-8°C requirement",
    include_in_context=True  # ✅ Included in next call
)

# Add response (archive)
orchestrator.add_to_memory(
    role="assistant",
    content="Task decomposed into 5 subtasks",
    include_in_context=False  # ❌ Archived, saves tokens
)

# Get filtered context
context = orchestrator.memory.get_context_messages()
# Returns only messages with include_in_context=True

# Clear memory completely
orchestrator.clear_memory()
```

### 3. Multi-Stop Delivery

```python
import asyncio
from app.agents import MasterOrchestrator

async def multi_stop_delivery():
    orchestrator = MasterOrchestrator()
    
    # Complex goal with multiple stops
    complex_goal = {
        "goal": "Deliver perishables across 3 stops: Farm→Hub→Market→Retailer",
        "source_location": "farm_belgaum",
        "constraints": {
            "temperature_range": "2-5°C",  # Stricter for dairy
            "product_type": "dairy",
            "regulatory_standards": ["FSSAI", "Dairy Standards"]
        },
        "resources": {
            "vehicles": 1,
            "crew_size": 2,
            "refrigeration_backup": True
        },
        "metadata": {
            "stops": [
                {"location": "hub_bangalore", "duration_minutes": 15},
                {"location": "market_koramangala", "duration_minutes": 30},
                {"location": "retail_indiranagar", "duration_minutes": 20}
            ]
        }
    }
    
    result = await orchestrator.process(complex_goal)
    
    # Analyze decomposition
    if result["status"] == "success":
        tasks = result["decomposition"]["subtasks"]
        
        print("📋 Multi-Stop Delivery Plan:")
        print(f"Total Subtasks: {len(tasks)}")
        print(f"Estimated Duration: {result['decomposition']['estimated_duration_minutes']} minutes")
        
        # Show task dependencies
        deps = result["decomposition"]["dependencies"]
        print(f"\n🔗 Task Dependencies:")
        for task_id, depends_on in deps.items():
            print(f"  Task {task_id} depends on: {depends_on}")
        
        # Show risk factors
        for risk in result["decomposition"].get("risk_factors", []):
            print(f"\n⚠️  Risk: {risk['risk']}")
            print(f"   Mitigation: {risk['mitigation']}")
            print(f"   Severity: {risk['severity']}")

asyncio.run(multi_stop_delivery())
```

### 4. Real-time Monitoring Integration

```python
import asyncio
from app.agents import MasterOrchestrator

class DeliveryMonitor:
    def __init__(self):
        self.orchestrator = MasterOrchestrator()
        self.active_deliveries = {}
    
    async def start_delivery(self, goal):
        """Start new delivery and get plan"""
        result = await self.orchestrator.process(goal)
        orch_id = result["orchestration_id"]
        self.active_deliveries[orch_id] = {
            "plan": result["decomposition"],
            "status": "in_progress"
        }
        return orch_id
    
    async def on_sensor_update(self, orch_id, sensor_data):
        """Handle sensor data (temperature, location, etc.)"""
        
        # Check for temperature excursion
        if sensor_data["temperature"] > 8:
            print(f"⚠️  Temperature excursion detected: {sensor_data['temperature']}°C")
            
            # Trigger contingency handling
            response = await self.orchestrator.handle_contingency(
                orch_id,
                {
                    "type": "temperature_excursion",
                    "severity": "high",
                    "current_temp": sensor_data["temperature"],
                    "location": sensor_data["location"]
                }
            )
            
            print(f"🚨 Action: {response['action']}")
            return response
        
        return {"status": "normal"}

# Usage
async def main():
    monitor = DeliveryMonitor()
    
    # Start delivery
    goal = {
        "goal": "Deliver 5 tons of tomatoes",
        "constraints": {"temperature_range": "4-8°C"},
        "resources": {"vehicles": 1}
    }
    
    orch_id = await monitor.start_delivery(goal)
    print(f"✅ Delivery started: {orch_id}")
    
    # Simulate sensor update
    sensor_data = {
        "temperature": 12,  # Excursion!
        "location": "highway_km_50",
        "timestamp": "2024-12-25T14:35:00Z"
    }
    
    response = await monitor.on_sensor_update(orch_id, sensor_data)

asyncio.run(main())
```

### 5. Batch Processing

```python
import asyncio
from app.agents import MasterOrchestrator

async def batch_process_deliveries(delivery_goals):
    """Process multiple delivery goals concurrently"""
    orchestrator = MasterOrchestrator()
    
    # Process all goals concurrently
    tasks = [
        orchestrator.process(goal)
        for goal in delivery_goals
    ]
    
    results = await asyncio.gather(*tasks)
    
    # Analyze results
    successful = sum(1 for r in results if r["status"] == "success")
    print(f"✅ Successful: {successful}/{len(delivery_goals)}")
    
    # Print summary
    for i, result in enumerate(results):
        if result["status"] == "success":
            decomp = result["decomposition"]
            print(f"\nDelivery {i+1}:")
            print(f"  Subtasks: {len(decomp['subtasks'])}")
            print(f"  Duration: {decomp['estimated_duration_minutes']} minutes")
            print(f"  Risks: {len(decomp.get('risk_factors', []))}")
    
    return results

# Example
deliveries = [
    {
        "goal": "Deliver tomatoes from Belgaum to Bangalore",
        "constraints": {"temperature_range": "4-8°C"},
        "resources": {"vehicles": 2}
    },
    {
        "goal": "Deliver dairy from Bangalore to Chennai",
        "constraints": {"temperature_range": "2-5°C"},
        "resources": {"vehicles": 1}
    },
    {
        "goal": "Deliver vegetables from Kerala to Cochin Hub",
        "constraints": {"temperature_range": "5-10°C"},
        "resources": {"vehicles": 2, "backup_vehicles": 1}
    }
]

asyncio.run(batch_process_deliveries(deliveries))
```

### 6. Performance Metrics

```python
import asyncio
import time
from app.agents import MasterOrchestrator, MemoryIsolationStrategy

async def analyze_performance():
    """Compare TTFT across isolation strategies"""
    
    goal = {
        "goal": "Deliver 5 tons of tomatoes from Belgaum to Bangalore",
        "constraints": {"temperature_range": "4-8°C"},
        "resources": {"vehicles": 2}
    }
    
    print("📊 Performance Analysis\n")
    
    for strategy in [MemoryIsolationStrategy.IMMEDIATE, 
                     MemoryIsolationStrategy.FULL]:
        orchestrator = MasterOrchestrator(
            memory_isolation=strategy
        )
        
        # Measure TTFT
        start = time.time()
        result = await orchestrator.process(goal)
        elapsed = (time.time() - start) * 1000  # Convert to ms
        
        tokens_estimate = len(orchestrator.memory.get_context_messages())
        
        print(f"Strategy: {strategy.value}")
        print(f"  TTFT: {elapsed:.1f}ms")
        print(f"  Context Tokens: ~{tokens_estimate * 30}")  # Rough estimate
        print(f"  Memory Messages: {len(orchestrator.memory.messages)}")
        print()

asyncio.run(analyze_performance())
```

## Configuration Reference

### AgentConfig Parameters

```python
from app.agents import AgentConfig

config = AgentConfig(
    name="MasterOrchestrator",           # Unique identifier
    model="gemini-3-pro",                # Vertex AI model (frozen)
    temperature=0.1,                     # Deterministic (frozen at 0.1)
    max_tokens=4096,                     # Max response length
    top_p=0.95,                          # Nucleus sampling
    top_k=40,                            # Top-k sampling
    region="us-central1",                # Vertex AI region
    project_id="krishisetu-dev",         # GCP Project
    memory_isolation=MemoryIsolationStrategy.IMMEDIATE  # Context Drop strategy
)
```

## Error Handling

```python
import asyncio
from app.agents import MasterOrchestrator

async def handle_errors():
    orchestrator = MasterOrchestrator()
    
    # Scenario 1: Invalid goal
    try:
        result = await orchestrator.process({
            "goal": "",  # Empty goal
            "constraints": {}
        })
        if result["status"] == "error":
            print(f"❌ Error: {result['error']}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    
    # Scenario 2: Missing resources
    try:
        result = await orchestrator.process({
            "goal": "Deliver products",
            "resources": {}  # No vehicles specified
        })
        # Orchestrator should handle gracefully
    except Exception as e:
        print(f"❌ Exception: {e}")

asyncio.run(handle_errors())
```

## Testing

```python
# tests/test_orchestrator.py
import pytest
import asyncio
from app.agents import MasterOrchestrator

@pytest.mark.asyncio
async def test_decompose_delivery_goal():
    orchestrator = MasterOrchestrator()
    
    result = await orchestrator.process({
        "goal": "Deliver 5 tons of tomatoes",
        "constraints": {"temperature_range": "4-8°C"},
        "resources": {"vehicles": 2}
    })
    
    assert result["status"] == "success"
    assert len(result["decomposition"]["subtasks"]) > 0
    assert result["temperature"] == 0.1
    assert result["memory_isolation"] == "immediate"

@pytest.mark.asyncio
async def test_contingency_handling():
    orchestrator = MasterOrchestrator()
    
    response = await orchestrator.handle_contingency(
        "orch_test_123",
        {"type": "temperature_excursion", "severity": "high"}
    )
    
    assert "status" in response
    assert "action" in response
```

---

**Examples Updated**: April 28, 2026  
**Framework**: FastAPI + Vertex AI (Gemini 3 Pro)  
**Temperature**: 0.1 (Frozen - Deterministic)  
**Context Strategy**: IMMEDIATE (TTFT Optimized)
