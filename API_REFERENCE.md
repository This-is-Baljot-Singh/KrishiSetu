# KrishiSetu Orchestration API Reference

## Base URL

```
http://localhost:8000/api/v1/orchestration
```

## API Endpoints

### 1. POST `/decompose`

Decompose a high-level delivery goal into executable subtasks using MasterOrchestrator.

#### Request

**Method**: `POST`
**Endpoint**: `/api/v1/orchestration/decompose`
**Content-Type**: `application/json`

**Body Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `goal` | string | ✅ Yes | High-level delivery objective (e.g., "Deliver 5 tons of tomatoes from Farm A to Hub B") |
| `source_location` | string | ❌ No | Source location ID or name |
| `destination_location` | string | ❌ No | Destination location ID or name |
| `product_quantity` | number | ❌ No | Product quantity in tons |
| `constraints` | object | ❌ No | Delivery constraints (see schema below) |
| `resources` | object | ❌ No | Available resources (see schema below) |
| `metadata` | object | ❌ No | Additional metadata |

**Constraints Schema**:
```json
{
  "temperature_range": "4-8°C",
  "deadline": "2024-12-25T18:00:00Z",
  "max_humidity": 75.0,
  "product_type": "produce",
  "regulatory_standards": ["FSSAI", "Cold Chain Guidelines"]
}
```

**Resources Schema**:
```json
{
  "vehicles": 2,
  "crew_size": 4,
  "available_hubs": ["hub_01", "hub_02"],
  "backup_vehicles": 1
}
```

#### Example Request

```bash
curl -X POST http://localhost:8000/api/v1/orchestration/decompose \
  -H "Content-Type: application/json" \
  -d '{
    "goal": "Deliver 5 tons of fresh tomatoes from Belgaum Farmer Cooperative to Bangalore Regional Distribution Hub",
    "source_location": "belgaum_coop_01",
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
  }'
```

#### Response

**Status Code**: `200 OK`
**Content-Type**: `application/json`

```json
{
  "status": "success",
  "orchestration_id": "orch_a1b2c3d4e5f6",
  "decomposition": {
    "main_task": "Deliver 5 tons of fresh tomatoes...",
    "subtasks": [
      {
        "id": 1,
        "task": "Vehicle pre-trip inspection and cold-chain verification",
        "description": "Verify refrigeration unit is operational, temperature set correctly, no leaks",
        "duration_minutes": 30,
        "responsible_team": "mechanics",
        "success_criteria": [
          "Unit temp at setpoint (5°C)",
          "No leaks detected",
          "All gauges functional"
        ]
      },
      {
        "id": 2,
        "task": "Load products with temperature monitoring",
        "description": "Load products into refrigerated vehicle and activate temperature logging",
        "duration_minutes": 45,
        "responsible_team": "loading_crew",
        "success_criteria": [
          "All 5 tons loaded",
          "Temp logger active and recording",
          "Load distribution balanced"
        ]
      },
      {
        "id": 3,
        "task": "Route planning and departure",
        "description": "Confirm optimal route considering cold-chain requirements and traffic patterns",
        "duration_minutes": 15,
        "responsible_team": "dispatch",
        "success_criteria": [
          "Route confirmed with dispatch",
          "Driver briefed on cold-chain requirements",
          "Emergency contact list distributed"
        ]
      },
      {
        "id": 4,
        "task": "Real-time monitoring during transit",
        "description": "Monitor temperature, location, and vehicle health throughout 200km journey",
        "duration_minutes": 240,
        "responsible_team": "monitoring",
        "success_criteria": [
          "Temperature maintained 4-8°C",
          "On-time arrival at hub",
          "No anomalies reported"
        ]
      },
      {
        "id": 5,
        "task": "Delivery and product verification",
        "description": "Verify product quality, sign off with recipient, document any issues",
        "duration_minutes": 30,
        "responsible_team": "delivery_crew",
        "success_criteria": [
          "Products verified for quality",
          "Signed documentation received",
          "No cold-chain lapses detected"
        ]
      }
    ],
    "priority_order": [1, 2, 3, 4, 5],
    "dependencies": {
      "2": [1],
      "3": [2],
      "4": [3],
      "5": [4]
    },
    "estimated_duration_minutes": 360,
    "risk_factors": [
      {
        "risk": "Temperature excursion during transit",
        "mitigation": "Real-time monitoring with auto-alerts if temp >8°C. Backup cooling unit in vehicle.",
        "severity": "high"
      },
      {
        "risk": "Vehicle breakdown on highway",
        "mitigation": "Pre-trip inspection, backup vehicle on standby, immediate transfer protocol",
        "severity": "high"
      },
      {
        "risk": "Traffic delays causing delivery window miss",
        "mitigation": "Dynamic route optimization, 30-minute buffer in schedule",
        "severity": "medium"
      },
      {
        "risk": "Product spoilage from loading errors",
        "mitigation": "Trained loading crew, weight distribution verification",
        "severity": "medium"
      }
    ]
  },
  "model_used": "gemini-3-pro",
  "temperature": 0.1,
  "memory_isolation": "immediate"
}
```

#### Error Responses

**422 Unprocessable Entity**: Orchestration failed
```json
{
  "status": "error",
  "error": "Cannot decompose goal: Missing critical constraints",
  "model_used": "gemini-3-pro"
}
```

**500 Internal Server Error**: Server error
```json
{
  "detail": "Internal server error: Connection to Vertex AI failed"
}
```

---

### 2. POST `/contingency`

Report and handle runtime contingency events during delivery.

#### Request

**Method**: `POST`
**Endpoint**: `/api/v1/orchestration/contingency`
**Content-Type**: `application/json`

**Body Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `orchestration_id` | string | ✅ Yes | ID of affected orchestration (from decompose response) |
| `event_type` | string | ✅ Yes | Type of event: temperature_excursion, vehicle_breakdown, route_blocked, delivery_delay |
| `severity` | string | ❌ No | Event severity: low, medium, high (default: medium) |
| `details` | object | ❌ No | Event-specific details |
| `metadata` | object | ❌ No | Additional metadata |

**Supported Event Types**:

| Event Type | Description | Typical Details |
|-----------|-------------|-----------------|
| `temperature_excursion` | Product temperature out of range | current_temp, acceptable_range, location |
| `vehicle_breakdown` | Vehicle malfunction | reason, component_failed, current_location |
| `route_blocked` | Route unavailable | blocked_road, alternate_distance, cause |
| `delivery_delay` | Unexpected delay | reason, delay_minutes, current_location |

#### Example Request - Temperature Excursion

```bash
curl -X POST http://localhost:8000/api/v1/orchestration/contingency \
  -H "Content-Type: application/json" \
  -d '{
    "orchestration_id": "orch_a1b2c3d4e5f6",
    "event_type": "temperature_excursion",
    "severity": "high",
    "details": {
      "current_temp": 12,
      "acceptable_range": "4-8°C",
      "location": "highway_km_50",
      "duration_minutes": 5,
      "cause": "Compressor malfunction"
    }
  }'
```

#### Example Request - Vehicle Breakdown

```bash
curl -X POST http://localhost:8000/api/v1/orchestration/contingency \
  -H "Content-Type: application/json" \
  -d '{
    "orchestration_id": "orch_a1b2c3d4e5f6",
    "event_type": "vehicle_breakdown",
    "severity": "high",
    "details": {
      "reason": "Engine overheat",
      "component_failed": "cooling_system",
      "current_location": "highway_bangalore_exit",
      "estimated_repair_time_minutes": 60
    }
  }'
```

#### Response

**Status Code**: `200 OK`
**Content-Type**: `application/json`

```json
{
  "status": "contingency_handled",
  "orchestration_id": "orch_a1b2c3d4e5f6",
  "action": "Activate backup refrigeration unit. Current temp maintained at 6°C. Reroute to Bangalore airport road (10km alternate). Estimated delay: 15 minutes.",
  "severity": "high",
  "updated_plan": {
    "reroute": "Use Bangalore airport road to bypass traffic",
    "backup_systems_activated": ["secondary_compressor", "ice_backup"],
    "estimated_additional_time": 15,
    "new_delivery_eta": "2024-12-25T16:45:00Z",
    "notifications_sent": ["driver", "hub_manager", "monitoring_center"]
  }
}
```

#### Error Responses

**500 Internal Server Error**:
```json
{
  "detail": "Failed to handle contingency: Invalid orchestration ID"
}
```

---

### 3. GET `/health`

Check the health status of the orchestration service.

#### Request

**Method**: `GET`
**Endpoint**: `/api/v1/orchestration/health`

#### Example Request

```bash
curl http://localhost:8000/api/v1/orchestration/health
```

#### Response

**Status Code**: `200 OK`
**Content-Type**: `application/json`

```json
{
  "status": "healthy",
  "service": "MasterOrchestrator",
  "model": "gemini-3-pro",
  "temperature": 0.1,
  "memory_isolation": "immediate",
  "region": "us-central1",
  "project_id": "krishisetu-dev"
}
```

#### Error Response

**503 Service Unavailable**:
```json
{
  "detail": "Orchestration service unavailable: Vertex AI connection failed"
}
```

---

### 4. POST `/test`

Test the orchestration system with a predefined sample delivery goal.

#### Request

**Method**: `POST`
**Endpoint**: `/api/v1/orchestration/test`
**Content-Type**: `application/json`

No request body required. Uses a built-in test goal.

#### Example Request

```bash
curl -X POST http://localhost:8000/api/v1/orchestration/test
```

#### Response

Same as `/decompose` endpoint with sample delivery goal.

```json
{
  "status": "success",
  "orchestration_id": "orch_test_...",
  "decomposition": { ... },
  "model_used": "gemini-3-pro",
  "temperature": 0.1,
  "memory_isolation": "immediate"
}
```

---

## Response Codes

| Code | Status | Meaning |
|------|--------|---------|
| 200 | OK | Request successful |
| 400 | Bad Request | Invalid request format |
| 422 | Unprocessable Entity | Orchestration failed (invalid goal/constraints) |
| 500 | Internal Server Error | Server-side error |
| 503 | Service Unavailable | Orchestration service not available |

---

## Important Parameters

### Temperature Parameter

```json
{
  "temperature": 0.1
}
```

**Frozen at 0.1** - This ensures **deterministic, reproducible results** for critical cold-chain decisions. Cannot be modified.

- ✅ **Benefits**: Predictable, safe, compliance-friendly
- ❌ **Not randomized**: Different from typical LLM usage
- 🎯 **Use case**: Food safety relies on deterministic behavior

### Memory Isolation Parameter

```json
{
  "memory_isolation": "immediate"
}
```

**Context Drop Strategy** for optimized Time-to-First-Token (TTFT):
- Reduces processing time by ~70%
- Minimizes token usage
- Only necessary context sent to model
- Perfect for real-time cold-chain decisions

---

## Best Practices

### 1. Always Include Temperature/Product Type in Constraints

```json
{
  "constraints": {
    "temperature_range": "4-8°C",        // Required for cold-chain
    "product_type": "produce",           // Affects decision logic
    "regulatory_standards": ["FSSAI"]   // Ensures compliance
  }
}
```

### 2. Provide Realistic Resource Estimates

```json
{
  "resources": {
    "vehicles": 2,              // Don't underestimate
    "crew_size": 4,
    "backup_vehicles": 1        // Always have backup for food safety
  }
}
```

### 3. Use Orchestration IDs for Tracking

```bash
# Save orchestration_id for follow-up calls
ORCH_ID=$(curl -s -X POST ... | jq -r '.orchestration_id')

# Use for contingency reporting
curl -X POST .../contingency \
  -d "{ \"orchestration_id\": \"$ORCH_ID\", ... }"
```

### 4. React Quickly to High-Severity Contingencies

Temperature excursions at severity "high" should be acted upon within seconds:
- Activate backup systems immediately
- Notify all stakeholders
- Consider emergency rerouting

---

## Integration Examples

### Python Client

```python
import requests
import json

BASE_URL = "http://localhost:8000/api/v1/orchestration"

def decompose_delivery(goal):
    """Decompose delivery goal"""
    response = requests.post(
        f"{BASE_URL}/decompose",
        json={
            "goal": goal,
            "constraints": {"temperature_range": "4-8°C"},
            "resources": {"vehicles": 2}
        }
    )
    return response.json()

def handle_contingency(orch_id, event_type, severity):
    """Handle contingency event"""
    response = requests.post(
        f"{BASE_URL}/contingency",
        json={
            "orchestration_id": orch_id,
            "event_type": event_type,
            "severity": severity
        }
    )
    return response.json()

# Usage
result = decompose_delivery("Deliver 5 tons of tomatoes...")
orch_id = result["orchestration_id"]

# Handle contingency
contingency = handle_contingency(orch_id, "temperature_excursion", "high")
```

### JavaScript/Node Client

```javascript
const BASE_URL = "http://localhost:8000/api/v1/orchestration";

async function decomposeDelivery(goal) {
    const response = await fetch(`${BASE_URL}/decompose`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            goal: goal,
            constraints: { temperature_range: "4-8°C" },
            resources: { vehicles: 2, crew_size: 4 }
        })
    });
    return await response.json();
}

// Usage
const result = await decomposeDelivery("Deliver 5 tons of tomatoes...");
const orchId = result.orchestration_id;
```

---

## Rate Limiting

Currently no rate limiting is enforced. Production deployment should implement:
- Per-IP rate limits
- Per-API-key quotas
- Circuit breakers for cascading failures

---

## Documentation Links

- [Agent Architecture](./AGENT_ARCHITECTURE.md)
- [Usage Examples](./ORCHESTRATOR_EXAMPLES.md)
- [Main README](./README.md)
- [Setup Guide](./SETUP_COMPLETE.md)

---

**API Version**: 1.0  
**Last Updated**: April 28, 2026  
**Model**: Gemini 3 Pro (Vertex AI)  
**Temperature**: 0.1 (Frozen - Deterministic)
