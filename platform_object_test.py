"""
Platform Object Milestone Verification Test
Tests the Generic Platform Object abstraction and Definition refactor.

Every definition document should now be a Platform Object with:
- __platform_object__: true
- platform_object_version: "1.0.0"
- metadata: {created_at, updated_at, created_by, updated_by, labels, annotations, deprecated, deprecation_reason}
- ownership: {owner_id, owner_type, owner_name, workspace_id, org_id}
- permissions: {read, write, execute, delete, share, roles}

All legacy fields must still be present.
"""
import requests
import time
import json
from typing import Dict, Any, List

# Backend URL from frontend/.env
BASE_URL = "https://layered-runtime-arch.preview.emergentagent.com/api"

class TestResults:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []
    
    def add_pass(self, test_name: str, details: str = ""):
        self.passed.append(f"✅ {test_name}" + (f": {details}" if details else ""))
    
    def add_fail(self, test_name: str, details: str):
        self.failed.append(f"❌ {test_name}: {details}")
    
    def add_warning(self, test_name: str, details: str):
        self.warnings.append(f"⚠️  {test_name}: {details}")
    
    def print_summary(self):
        print("\n" + "="*80)
        print("PLATFORM OBJECT MILESTONE - TEST SUMMARY")
        print("="*80)
        
        if self.failed:
            print("\n🔴 FAILED TESTS:")
            for fail in self.failed:
                print(f"  {fail}")
        
        if self.warnings:
            print("\n🟡 WARNINGS:")
            for warn in self.warnings:
                print(f"  {warn}")
        
        if self.passed:
            print("\n🟢 PASSED TESTS:")
            for pass_test in self.passed:
                print(f"  {pass_test}")
        
        print("\n" + "="*80)
        print(f"Total: {len(self.passed)} passed, {len(self.failed)} failed, {len(self.warnings)} warnings")
        print("="*80 + "\n")

results = TestResults()

# Required PO fields
REQUIRED_PO_FIELDS = ["__platform_object__", "platform_object_version", "metadata", "ownership", "permissions"]

# Required metadata sub-fields
REQUIRED_METADATA_FIELDS = ["created_at", "updated_at", "created_by", "updated_by", "labels", "annotations", "deprecated", "deprecation_reason"]

# Required ownership sub-fields
REQUIRED_OWNERSHIP_FIELDS = ["owner_id", "owner_type", "owner_name", "workspace_id", "org_id"]

# Required permissions sub-fields
REQUIRED_PERMISSIONS_FIELDS = ["read", "write", "execute", "delete", "share", "roles"]

# Required legacy top-level fields
REQUIRED_LEGACY_FIELDS = ["id", "type", "key", "name", "description", "category", "icon", "color", "version", 
                          "schema", "ui_schema", "execution", "validation", "tags", "author", "visibility", 
                          "enabled", "extras", "created_at", "updated_at"]

def verify_platform_object_structure(doc: Dict[str, Any], doc_name: str = "document") -> List[str]:
    """Verify that a document has all required Platform Object fields. Returns list of issues."""
    issues = []
    
    # Check PO marker
    if not doc.get("__platform_object__"):
        issues.append(f"{doc_name}: Missing or false __platform_object__")
    
    # Check PO version
    if doc.get("platform_object_version") != "1.0.0":
        issues.append(f"{doc_name}: platform_object_version is '{doc.get('platform_object_version')}', expected '1.0.0'")
    
    # Check metadata section
    metadata = doc.get("metadata")
    if not isinstance(metadata, dict):
        issues.append(f"{doc_name}: metadata is not an object")
    else:
        for field in REQUIRED_METADATA_FIELDS:
            if field not in metadata:
                issues.append(f"{doc_name}: metadata.{field} is missing")
    
    # Check ownership section
    ownership = doc.get("ownership")
    if not isinstance(ownership, dict):
        issues.append(f"{doc_name}: ownership is not an object")
    else:
        for field in REQUIRED_OWNERSHIP_FIELDS:
            if field not in ownership:
                issues.append(f"{doc_name}: ownership.{field} is missing")
    
    # Check permissions section
    permissions = doc.get("permissions")
    if not isinstance(permissions, dict):
        issues.append(f"{doc_name}: permissions is not an object")
    else:
        for field in REQUIRED_PERMISSIONS_FIELDS:
            if field not in permissions:
                issues.append(f"{doc_name}: permissions.{field} is missing")
            elif field != "roles" and not isinstance(permissions.get(field), list):
                issues.append(f"{doc_name}: permissions.{field} is not a list")
    
    # Check legacy fields
    for field in REQUIRED_LEGACY_FIELDS:
        if field not in doc:
            issues.append(f"{doc_name}: Legacy field '{field}' is missing")
    
    return issues

def test_1_list_all_definitions():
    """Test 1: GET /api/definitions (no filter) - should return >= 11 definitions with all PO fields"""
    print("\n[1] Testing GET /api/definitions (no filter)...")
    
    try:
        resp = requests.get(f"{BASE_URL}/definitions", timeout=10)
        
        if resp.status_code != 200:
            results.add_fail("GET /api/definitions", f"Expected 200, got {resp.status_code}")
            return []
        
        definitions = resp.json()
        
        if not isinstance(definitions, list):
            results.add_fail("GET /api/definitions", f"Expected list, got {type(definitions)}")
            return []
        
        if len(definitions) < 11:
            results.add_fail("GET /api/definitions", f"Expected >= 11 definitions, got {len(definitions)}")
            return definitions
        
        results.add_pass("GET /api/definitions count", f"Returned {len(definitions)} definitions (>= 11)")
        
        # Verify EVERY returned document has proper PO structure
        all_issues = []
        for i, doc in enumerate(definitions):
            doc_id = doc.get("id", f"index-{i}")
            doc_name = f"{doc.get('type', 'unknown')}:{doc.get('key', 'unknown')} ({doc_id})"
            issues = verify_platform_object_structure(doc, doc_name)
            all_issues.extend(issues)
        
        if all_issues:
            # Group issues by type for clearer reporting
            results.add_fail("GET /api/definitions PO structure", 
                           f"Found {len(all_issues)} issues across {len(definitions)} definitions:\n    " + 
                           "\n    ".join(all_issues[:10]) + 
                           (f"\n    ... and {len(all_issues) - 10} more" if len(all_issues) > 10 else ""))
        else:
            results.add_pass("GET /api/definitions PO structure", 
                           f"All {len(definitions)} definitions have complete PO structure")
        
        return definitions
    
    except Exception as e:
        results.add_fail("GET /api/definitions", f"Exception: {str(e)}")
        return []

def test_2_filter_by_type_and_category(definitions: List[Dict]):
    """Test 2: GET /api/definitions?type=agent and ?type=agent&category=Logic"""
    print("\n[2] Testing GET /api/definitions with filters...")
    
    # Test type filter
    try:
        resp = requests.get(f"{BASE_URL}/definitions", params={"type": "agent"}, timeout=10)
        
        if resp.status_code != 200:
            results.add_fail("GET /api/definitions?type=agent", f"Expected 200, got {resp.status_code}")
        else:
            agents = resp.json()
            if not isinstance(agents, list):
                results.add_fail("GET /api/definitions?type=agent", f"Expected list, got {type(agents)}")
            else:
                # Verify all have type="agent"
                non_agents = [d for d in agents if d.get("type") != "agent"]
                if non_agents:
                    results.add_fail("GET /api/definitions?type=agent", 
                                   f"Found {len(non_agents)} non-agent definitions in results")
                else:
                    results.add_pass("GET /api/definitions?type=agent", 
                                   f"Returned {len(agents)} agent definitions, all have type='agent'")
    except Exception as e:
        results.add_fail("GET /api/definitions?type=agent", f"Exception: {str(e)}")
    
    # Test type + category filter
    try:
        resp = requests.get(f"{BASE_URL}/definitions", 
                          params={"type": "agent", "category": "Logic"}, 
                          timeout=10)
        
        if resp.status_code != 200:
            results.add_fail("GET /api/definitions?type=agent&category=Logic", 
                           f"Expected 200, got {resp.status_code}")
        else:
            logic_agents = resp.json()
            if not isinstance(logic_agents, list):
                results.add_fail("GET /api/definitions?type=agent&category=Logic", 
                               f"Expected list, got {type(logic_agents)}")
            else:
                # Verify all have type="agent" and category="Logic"
                mismatched = [d for d in logic_agents 
                            if d.get("type") != "agent" or d.get("category") != "Logic"]
                if mismatched:
                    results.add_fail("GET /api/definitions?type=agent&category=Logic", 
                                   f"Found {len(mismatched)} definitions not matching filters")
                else:
                    results.add_pass("GET /api/definitions?type=agent&category=Logic", 
                                   f"Returned {len(logic_agents)} definitions, all match type='agent' and category='Logic'")
    except Exception as e:
        results.add_fail("GET /api/definitions?type=agent&category=Logic", f"Exception: {str(e)}")

def test_3_get_definition_by_id_and_key():
    """Test 3: GET /api/definitions/<id> and GET /api/definitions/agent:trigger"""
    print("\n[3] Testing GET /api/definitions/<id> and type:key lookup...")
    
    # First, get a definition to test with
    try:
        resp = requests.get(f"{BASE_URL}/definitions", params={"type": "agent"}, timeout=10)
        if resp.status_code != 200 or not resp.json():
            results.add_fail("GET /api/definitions/<id>", "Could not fetch definitions for test setup")
            return
        
        test_def = resp.json()[0]
        test_id = test_def.get("id")
        
        # Test by ID
        resp = requests.get(f"{BASE_URL}/definitions/{test_id}", timeout=10)
        if resp.status_code != 200:
            results.add_fail("GET /api/definitions/<id>", f"Expected 200, got {resp.status_code}")
        else:
            doc = resp.json()
            issues = verify_platform_object_structure(doc, f"definition {test_id}")
            if issues:
                results.add_fail("GET /api/definitions/<id>", 
                               f"PO structure issues: {', '.join(issues[:3])}")
            else:
                results.add_pass("GET /api/definitions/<id>", 
                               f"Retrieved {test_id}, has complete PO structure")
    except Exception as e:
        results.add_fail("GET /api/definitions/<id>", f"Exception: {str(e)}")
    
    # Test by type:key (agent:trigger)
    try:
        resp = requests.get(f"{BASE_URL}/definitions/agent:trigger", timeout=10)
        if resp.status_code != 200:
            results.add_fail("GET /api/definitions/agent:trigger", f"Expected 200, got {resp.status_code}")
        else:
            doc = resp.json()
            if doc.get("type") != "agent" or doc.get("key") != "trigger":
                results.add_fail("GET /api/definitions/agent:trigger", 
                               f"Expected type='agent' key='trigger', got type='{doc.get('type')}' key='{doc.get('key')}'")
            else:
                issues = verify_platform_object_structure(doc, "agent:trigger")
                if issues:
                    results.add_fail("GET /api/definitions/agent:trigger", 
                                   f"PO structure issues: {', '.join(issues[:3])}")
                else:
                    results.add_pass("GET /api/definitions/agent:trigger", 
                                   "Retrieved via type:key, has complete PO structure")
    except Exception as e:
        results.add_fail("GET /api/definitions/agent:trigger", f"Exception: {str(e)}")

def test_4_create_definition():
    """Test 4: POST /api/definitions - create new definition with PO fields"""
    print("\n[4] Testing POST /api/definitions (create)...")
    
    payload = {
        "type": "agent",
        "key": "po_unit_test_agent",
        "name": "PO Unit Test Agent",
        "description": "Created by tests",
        "category": "Test",
        "author": "qa-bot",  # Must set author to non-system to allow deletion
        "ui_schema": [{"key": "x", "label": "X", "type": "text", "default": "y"}],
        "execution": {"kind": "python_builtin", "handler": "run_trigger"},
        "tags": ["test", "po"],
        "permissions": {"read": ["public"], "execute": ["public"]},
        "ownership": {"owner_id": "qa-bot", "owner_type": "user", "owner_name": "QA Bot"}
    }
    
    try:
        resp = requests.post(f"{BASE_URL}/definitions", json=payload, timeout=10)
        
        if resp.status_code != 200:
            results.add_fail("POST /api/definitions", 
                           f"Expected 200, got {resp.status_code}: {resp.text}")
            return None
        
        created = resp.json()
        created_id = created.get("id")
        
        if not created_id:
            results.add_fail("POST /api/definitions", "No id in response")
            return None
        
        # Verify PO marker
        if not created.get("__platform_object__"):
            results.add_fail("POST /api/definitions", "__platform_object__ is not true")
            return created_id
        
        # Verify supplied ownership is reflected
        ownership = created.get("ownership", {})
        if ownership.get("owner_id") != "qa-bot":
            results.add_fail("POST /api/definitions", 
                           f"ownership.owner_id is '{ownership.get('owner_id')}', expected 'qa-bot'")
        
        # Verify supplied permissions are reflected
        permissions = created.get("permissions", {})
        if "public" not in permissions.get("read", []):
            results.add_fail("POST /api/definitions", 
                           "permissions.read does not contain 'public'")
        
        # Verify metadata.created_by is populated
        metadata = created.get("metadata", {})
        if not metadata.get("created_by"):
            results.add_fail("POST /api/definitions", "metadata.created_by is not populated")
        
        # Verify full PO structure
        issues = verify_platform_object_structure(created, "newly created definition")
        if issues:
            results.add_fail("POST /api/definitions PO structure", 
                           f"Issues: {', '.join(issues[:3])}")
        else:
            results.add_pass("POST /api/definitions", 
                           f"Created definition {created_id} with complete PO structure, ownership and permissions reflected")
        
        return created_id
    
    except Exception as e:
        results.add_fail("POST /api/definitions", f"Exception: {str(e)}")
        return None

def test_5_update_definition(def_id: str):
    """Test 5: PUT /api/definitions/<id> - update and verify metadata.updated_at changes"""
    print("\n[5] Testing PUT /api/definitions/<id> (update)...")
    
    if not def_id:
        results.add_warning("PUT /api/definitions/<id>", "No definition ID from create test, skipping")
        return
    
    try:
        # Get current state
        resp = requests.get(f"{BASE_URL}/definitions/{def_id}", timeout=10)
        if resp.status_code != 200:
            results.add_fail("PUT /api/definitions/<id>", f"Could not fetch definition: {resp.status_code}")
            return
        
        before = resp.json()
        created_at_before = before.get("metadata", {}).get("created_at")
        updated_at_before = before.get("metadata", {}).get("updated_at")
        
        # Wait a moment to ensure timestamp difference
        time.sleep(0.1)
        
        # Update
        update_payload = {
            "name": "PO Unit Test Agent (Updated)",
            "description": "Updated by tests"
        }
        
        resp = requests.put(f"{BASE_URL}/definitions/{def_id}", json=update_payload, timeout=10)
        
        if resp.status_code != 200:
            results.add_fail("PUT /api/definitions/<id>", 
                           f"Expected 200, got {resp.status_code}: {resp.text}")
            return
        
        updated = resp.json()
        
        # Verify name and description updated
        if updated.get("name") != update_payload["name"]:
            results.add_fail("PUT /api/definitions/<id>", 
                           f"name not updated: expected '{update_payload['name']}', got '{updated.get('name')}'")
        
        if updated.get("description") != update_payload["description"]:
            results.add_fail("PUT /api/definitions/<id>", 
                           f"description not updated: expected '{update_payload['description']}', got '{updated.get('description')}'")
        
        # Verify metadata.updated_at changed
        metadata = updated.get("metadata", {})
        created_at_after = metadata.get("created_at")
        updated_at_after = metadata.get("updated_at")
        
        if created_at_after != created_at_before:
            results.add_fail("PUT /api/definitions/<id>", 
                           "metadata.created_at changed (should remain constant)")
        
        if updated_at_after == updated_at_before:
            results.add_fail("PUT /api/definitions/<id>", 
                           "metadata.updated_at did not change after update")
        elif updated_at_after <= updated_at_before:
            results.add_fail("PUT /api/definitions/<id>", 
                           f"metadata.updated_at is not newer: before={updated_at_before}, after={updated_at_after}")
        else:
            results.add_pass("PUT /api/definitions/<id>", 
                           f"Updated successfully, metadata.updated_at changed from {updated_at_before} to {updated_at_after}")
    
    except Exception as e:
        results.add_fail("PUT /api/definitions/<id>", f"Exception: {str(e)}")

def test_6_delete_definition(def_id: str):
    """Test 6: DELETE /api/definitions/<id>"""
    print("\n[6] Testing DELETE /api/definitions/<id>...")
    
    if not def_id:
        results.add_warning("DELETE /api/definitions/<id>", "No definition ID from create test, skipping")
        return
    
    try:
        resp = requests.delete(f"{BASE_URL}/definitions/{def_id}", timeout=10)
        
        if resp.status_code != 200:
            results.add_fail("DELETE /api/definitions/<id>", 
                           f"Expected 200, got {resp.status_code}: {resp.text}")
            return
        
        result = resp.json()
        if result.get("ok") != True:
            results.add_fail("DELETE /api/definitions/<id>", 
                           f"Expected {{ok: true}}, got {result}")
        else:
            results.add_pass("DELETE /api/definitions/<id>", 
                           f"Deleted definition {def_id} successfully")
        
        # Verify it's actually deleted
        resp = requests.get(f"{BASE_URL}/definitions/{def_id}", timeout=10)
        if resp.status_code == 404:
            results.add_pass("DELETE /api/definitions/<id> verification", 
                           "Definition no longer exists (404)")
        elif resp.status_code == 200:
            results.add_fail("DELETE /api/definitions/<id> verification", 
                           "Definition still exists after delete")
    
    except Exception as e:
        results.add_fail("DELETE /api/definitions/<id>", f"Exception: {str(e)}")

def test_7_legacy_agents_endpoint():
    """Test 7: GET /api/agents - legacy palette endpoint still works"""
    print("\n[7] Testing GET /api/agents (legacy palette endpoint)...")
    
    try:
        resp = requests.get(f"{BASE_URL}/agents", timeout=10)
        
        if resp.status_code != 200:
            results.add_fail("GET /api/agents", f"Expected 200, got {resp.status_code}")
            return
        
        agents = resp.json()
        
        if not isinstance(agents, list):
            results.add_fail("GET /api/agents", f"Expected list, got {type(agents)}")
            return
        
        if len(agents) < 11:
            results.add_fail("GET /api/agents", f"Expected >= 11 agents, got {len(agents)}")
            return
        
        # Verify expected shape: {type, label, category, icon, description, inputs, outputs, config_schema, definition_id, version}
        required_fields = ["type", "label", "category", "icon", "description", "inputs", "outputs", 
                          "config_schema", "definition_id", "version"]
        
        missing_fields = []
        for agent in agents:
            for field in required_fields:
                if field not in agent:
                    missing_fields.append(f"{agent.get('label', 'unknown')}.{field}")
        
        if missing_fields:
            results.add_fail("GET /api/agents shape", 
                           f"Missing fields: {', '.join(missing_fields[:5])}" + 
                           (f" and {len(missing_fields) - 5} more" if len(missing_fields) > 5 else ""))
        else:
            results.add_pass("GET /api/agents", 
                           f"Returned {len(agents)} agents with expected shape (type, label, category, icon, etc.)")
    
    except Exception as e:
        results.add_fail("GET /api/agents", f"Exception: {str(e)}")

def test_8_runtime_regression():
    """Test 8: Runtime regression - execute Customer Support Triage workflow"""
    print("\n[8] Testing runtime regression (Customer Support Triage execution)...")
    
    try:
        # Get workflows
        resp = requests.get(f"{BASE_URL}/workflows", timeout=10)
        if resp.status_code != 200:
            results.add_fail("Runtime regression", f"Could not fetch workflows: {resp.status_code}")
            return
        
        workflows = resp.json()
        support_wf = None
        
        for wf in workflows:
            if "Customer Support Triage" in wf.get("name", ""):
                support_wf = wf
                break
        
        if not support_wf:
            results.add_warning("Runtime regression", "Customer Support Triage workflow not found")
            return
        
        # Execute workflow
        print(f"    Executing '{support_wf['name']}'...")
        resp = requests.post(f"{BASE_URL}/execute/{support_wf['id']}", timeout=10)
        
        if resp.status_code != 200:
            results.add_fail("Runtime regression", f"Execute failed: {resp.status_code}")
            return
        
        exec_data = resp.json()
        execution_id = exec_data.get("execution_id")
        
        if not execution_id:
            results.add_fail("Runtime regression", "No execution_id returned")
            return
        
        print(f"    Execution started: {execution_id}")
        print(f"    Polling for completion (max 30s)...")
        
        # Poll for completion
        max_polls = 60  # 30 seconds
        final_status = None
        exec_doc = None
        
        for i in range(max_polls):
            time.sleep(0.5)
            resp = requests.get(f"{BASE_URL}/executions/{execution_id}", timeout=10)
            
            if resp.status_code != 200:
                results.add_fail("Runtime regression", f"Failed to get execution: {resp.status_code}")
                return
            
            exec_doc = resp.json()
            status = exec_doc.get("status")
            
            if status in ["success", "failed"]:
                final_status = status
                break
        
        if final_status != "success":
            if final_status == "failed":
                error = exec_doc.get("error", "Unknown error")
                results.add_fail("Runtime regression", f"Execution failed: {error}")
            else:
                results.add_fail("Runtime regression", 
                               f"Execution did not complete within 30s (status: {exec_doc.get('status')})")
            return
        
        # Verify node_status
        node_status = exec_doc.get("node_status", {})
        non_success = {k: v for k, v in node_status.items() if v not in ["success", "skipped"]}
        
        if non_success:
            results.add_fail("Runtime regression", 
                           f"Some nodes not success/skipped: {non_success}")
        else:
            duration = exec_doc.get("duration_ms", 0)
            results.add_pass("Runtime regression", 
                           f"Customer Support Triage executed successfully in {duration}ms, all {len(node_status)} nodes success/skipped")
    
    except Exception as e:
        results.add_fail("Runtime regression", f"Exception: {str(e)}")

def test_9_reject_unknown_type():
    """Test 9: POST /api/definitions with unknown type should return 400"""
    print("\n[9] Testing POST /api/definitions with unknown type (should reject)...")
    
    payload = {
        "type": "not-a-real-thing",
        "key": "test_invalid",
        "name": "Invalid Type Test"
    }
    
    try:
        resp = requests.post(f"{BASE_URL}/definitions", json=payload, timeout=10)
        
        if resp.status_code == 400:
            results.add_pass("POST /api/definitions (unknown type)", 
                           "Correctly rejected with 400")
        elif resp.status_code == 200:
            results.add_fail("POST /api/definitions (unknown type)", 
                           "Should have rejected unknown type with 400, but got 200")
            # Cleanup
            created = resp.json()
            if created.get("id"):
                requests.delete(f"{BASE_URL}/definitions/{created['id']}", timeout=10)
        else:
            results.add_fail("POST /api/definitions (unknown type)", 
                           f"Expected 400, got {resp.status_code}")
    
    except Exception as e:
        results.add_fail("POST /api/definitions (unknown type)", f"Exception: {str(e)}")

def test_10_reject_delete_system_definition():
    """Test 10: DELETE system-author definition should return 400"""
    print("\n[10] Testing DELETE on system-author definition (should reject)...")
    
    try:
        # Get agent:trigger which should be a system definition
        resp = requests.get(f"{BASE_URL}/definitions/agent:trigger", timeout=10)
        
        if resp.status_code != 200:
            results.add_warning("DELETE system definition", 
                              "Could not fetch agent:trigger for test")
            return
        
        trigger_def = resp.json()
        trigger_id = trigger_def.get("id")
        
        if trigger_def.get("author") != "system":
            results.add_warning("DELETE system definition", 
                              f"agent:trigger has author='{trigger_def.get('author')}', expected 'system'")
            return
        
        # Try to delete it
        resp = requests.delete(f"{BASE_URL}/definitions/{trigger_id}", timeout=10)
        
        if resp.status_code == 400:
            results.add_pass("DELETE system definition", 
                           "Correctly rejected deletion of system definition with 400")
        elif resp.status_code == 200:
            results.add_fail("DELETE system definition", 
                           "Should have rejected deletion of system definition with 400, but got 200")
        else:
            results.add_fail("DELETE system definition", 
                           f"Expected 400, got {resp.status_code}")
    
    except Exception as e:
        results.add_fail("DELETE system definition", f"Exception: {str(e)}")

def main():
    print("="*80)
    print("PLATFORM OBJECT MILESTONE VERIFICATION")
    print("="*80)
    print(f"Backend URL: {BASE_URL}")
    print("="*80)
    
    # Run all tests in order
    definitions = test_1_list_all_definitions()
    test_2_filter_by_type_and_category(definitions)
    test_3_get_definition_by_id_and_key()
    created_id = test_4_create_definition()
    test_5_update_definition(created_id)
    test_6_delete_definition(created_id)
    test_7_legacy_agents_endpoint()
    test_8_runtime_regression()
    test_9_reject_unknown_type()
    test_10_reject_delete_system_definition()
    
    # Print summary
    results.print_summary()
    
    # Return exit code
    return 0 if len(results.failed) == 0 else 1

if __name__ == "__main__":
    exit(main())
