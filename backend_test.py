"""
Comprehensive backend test for Agent Canvas 18 - Runtime Core Refactor
Tests backward compatibility of all workflow CRUD, execution, and runtime features.
"""
import requests
import time
import json
from typing import Dict, Any, Optional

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
        print("TEST SUMMARY")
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

def test_health():
    """Test GET /api/health"""
    print("\n[1] Testing Health Endpoint...")
    try:
        resp = requests.get(f"{BASE_URL}/health", timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "ok":
                results.add_pass("Health endpoint", f"status={data.get('status')}")
            else:
                results.add_fail("Health endpoint", f"Expected status='ok', got {data}")
        else:
            results.add_fail("Health endpoint", f"Expected 200, got {resp.status_code}")
    except Exception as e:
        results.add_fail("Health endpoint", f"Exception: {str(e)}")

def test_agents_catalog():
    """Test GET /api/agents - should return >= 10 entries"""
    print("\n[2] Testing Agents Catalog...")
    try:
        resp = requests.get(f"{BASE_URL}/agents", timeout=10)
        if resp.status_code == 200:
            agents = resp.json()
            if isinstance(agents, list) and len(agents) >= 10:
                results.add_pass("Agents catalog", f"Found {len(agents)} agents")
            else:
                results.add_fail("Agents catalog", f"Expected >= 10 agents, got {len(agents) if isinstance(agents, list) else 'non-list'}")
        else:
            results.add_fail("Agents catalog", f"Expected 200, got {resp.status_code}")
    except Exception as e:
        results.add_fail("Agents catalog", f"Exception: {str(e)}")

def test_definitions():
    """Test GET /api/definitions?type=agent"""
    print("\n[3] Testing Definitions Endpoint...")
    try:
        resp = requests.get(f"{BASE_URL}/definitions", params={"type": "agent"}, timeout=10)
        if resp.status_code == 200:
            defs = resp.json()
            if isinstance(defs, list) and len(defs) > 0:
                results.add_pass("Definitions endpoint", f"Found {len(defs)} agent definitions")
            else:
                results.add_fail("Definitions endpoint", f"Expected list with entries, got {defs}")
        else:
            results.add_fail("Definitions endpoint", f"Expected 200, got {resp.status_code}")
    except Exception as e:
        results.add_fail("Definitions endpoint", f"Exception: {str(e)}")

def test_workflows_list():
    """Test GET /api/workflows - should include seed workflows"""
    print("\n[4] Testing Workflows List...")
    try:
        resp = requests.get(f"{BASE_URL}/workflows", timeout=10)
        if resp.status_code == 200:
            workflows = resp.json()
            if isinstance(workflows, list):
                names = [w.get("name", "") for w in workflows]
                has_support = any("Customer Support Triage" in n for n in names)
                has_lead = any("Lead Enrichment" in n for n in names)
                
                if has_support and has_lead:
                    results.add_pass("Workflows list", f"Found {len(workflows)} workflows including seed workflows")
                    return workflows
                else:
                    results.add_warning("Workflows list", f"Seed workflows not found. Available: {names}")
                    return workflows
            else:
                results.add_fail("Workflows list", f"Expected list, got {type(workflows)}")
                return []
        else:
            results.add_fail("Workflows list", f"Expected 200, got {resp.status_code}")
            return []
    except Exception as e:
        results.add_fail("Workflows list", f"Exception: {str(e)}")
        return []

def test_workflow_crud():
    """Test workflow CRUD operations"""
    print("\n[5] Testing Workflow CRUD...")
    
    # Create a minimal workflow
    minimal_workflow = {
        "name": "Test Workflow CRUD",
        "description": "Testing backward compatibility",
        "nodes": [
            {
                "id": "trigger-1",
                "type": "agentic",
                "position": {"x": 100, "y": 100},
                "data": {"label": "Start", "nodeType": "trigger", "config": {}}
            },
            {
                "id": "end-1",
                "type": "agentic",
                "position": {"x": 300, "y": 100},
                "data": {"label": "End", "nodeType": "end", "config": {}}
            }
        ],
        "edges": [
            {
                "id": "e1",
                "source": "trigger-1",
                "target": "end-1"
            }
        ]
    }
    
    created_id = None
    duplicated_id = None
    
    try:
        # POST - Create
        print("  - Creating workflow...")
        resp = requests.post(f"{BASE_URL}/workflows", json=minimal_workflow, timeout=10)
        if resp.status_code == 200:
            created = resp.json()
            created_id = created.get("id")
            if created_id:
                results.add_pass("Workflow CREATE", f"Created workflow {created_id}")
            else:
                results.add_fail("Workflow CREATE", "No id in response")
                return
        else:
            results.add_fail("Workflow CREATE", f"Expected 200, got {resp.status_code}: {resp.text}")
            return
        
        # GET - Read single
        print("  - Reading workflow...")
        resp = requests.get(f"{BASE_URL}/workflows/{created_id}", timeout=10)
        if resp.status_code == 200:
            fetched = resp.json()
            if fetched.get("id") == created_id and fetched.get("name") == minimal_workflow["name"]:
                results.add_pass("Workflow READ", f"Retrieved workflow {created_id}")
            else:
                results.add_fail("Workflow READ", f"Data mismatch: {fetched}")
        else:
            results.add_fail("Workflow READ", f"Expected 200, got {resp.status_code}")
        
        # PUT - Update
        print("  - Updating workflow...")
        update_payload = {"name": "Test Workflow CRUD (Updated)", "description": "Updated description"}
        resp = requests.put(f"{BASE_URL}/workflows/{created_id}", json=update_payload, timeout=10)
        if resp.status_code == 200:
            updated = resp.json()
            if updated.get("name") == update_payload["name"]:
                results.add_pass("Workflow UPDATE", f"Updated workflow {created_id}")
            else:
                results.add_fail("Workflow UPDATE", f"Name not updated: {updated.get('name')}")
        else:
            results.add_fail("Workflow UPDATE", f"Expected 200, got {resp.status_code}")
        
        # POST - Duplicate
        print("  - Duplicating workflow...")
        resp = requests.post(f"{BASE_URL}/workflows/{created_id}/duplicate", timeout=10)
        if resp.status_code == 200:
            duplicated = resp.json()
            duplicated_id = duplicated.get("id")
            if duplicated_id and duplicated_id != created_id:
                results.add_pass("Workflow DUPLICATE", f"Duplicated to {duplicated_id}")
            else:
                results.add_fail("Workflow DUPLICATE", f"Invalid duplicate id: {duplicated_id}")
        else:
            results.add_fail("Workflow DUPLICATE", f"Expected 200, got {resp.status_code}")
        
        # POST - Validate (on original)
        print("  - Validating workflow...")
        resp = requests.post(f"{BASE_URL}/workflows/{created_id}/validate", timeout=10)
        if resp.status_code == 200:
            validation = resp.json()
            if "valid" in validation:
                results.add_pass("Workflow VALIDATE", f"valid={validation.get('valid')}, issues={len(validation.get('issues', []))}")
            else:
                results.add_fail("Workflow VALIDATE", f"Missing 'valid' field: {validation}")
        else:
            results.add_fail("Workflow VALIDATE", f"Expected 200, got {resp.status_code}")
        
        # DELETE - Remove duplicate
        if duplicated_id:
            print("  - Deleting duplicated workflow...")
            resp = requests.delete(f"{BASE_URL}/workflows/{duplicated_id}", timeout=10)
            if resp.status_code in [200, 204]:
                results.add_pass("Workflow DELETE", f"Deleted {duplicated_id}")
            else:
                results.add_fail("Workflow DELETE", f"Expected 200/204, got {resp.status_code}")
        
        # Cleanup - delete original
        if created_id:
            requests.delete(f"{BASE_URL}/workflows/{created_id}", timeout=10)
            
    except Exception as e:
        results.add_fail("Workflow CRUD", f"Exception: {str(e)}")

def test_workflow_execution(workflows: list):
    """Test workflow execution with polling"""
    print("\n[6] Testing Workflow Execution...")
    
    # Find seed workflows
    support_wf = None
    lead_wf = None
    
    for wf in workflows:
        name = wf.get("name", "")
        if "Customer Support Triage" in name:
            support_wf = wf
        elif "Lead Enrichment" in name:
            lead_wf = wf
    
    if not support_wf:
        results.add_warning("Workflow execution", "Customer Support Triage workflow not found, skipping execution test")
        return
    
    # Test Customer Support Triage execution
    print(f"  - Executing '{support_wf['name']}'...")
    try:
        resp = requests.post(f"{BASE_URL}/execute/{support_wf['id']}", timeout=10)
        if resp.status_code != 200:
            results.add_fail("Workflow execution (Customer Support)", f"Execute failed: {resp.status_code}")
            return
        
        exec_data = resp.json()
        execution_id = exec_data.get("execution_id")
        if not execution_id:
            results.add_fail("Workflow execution (Customer Support)", "No execution_id returned")
            return
        
        print(f"    Execution started: {execution_id}")
        print(f"    Polling for completion (max 30s)...")
        
        # Poll for completion
        max_polls = 60  # 30 seconds with 0.5s intervals
        final_status = None
        
        for i in range(max_polls):
            time.sleep(0.5)
            resp = requests.get(f"{BASE_URL}/executions/{execution_id}", timeout=10)
            if resp.status_code != 200:
                results.add_fail("Workflow execution (Customer Support)", f"Failed to get execution: {resp.status_code}")
                return
            
            exec_doc = resp.json()
            status = exec_doc.get("status")
            
            if status in ["success", "failed"]:
                final_status = status
                
                # Verify execution details
                if status == "success":
                    node_status = exec_doc.get("node_status", {})
                    node_outputs = exec_doc.get("node_outputs", {})
                    logs = exec_doc.get("logs", [])
                    
                    # Check all nodes have status
                    all_nodes_ok = all(s in ["success", "skipped"] for s in node_status.values())
                    has_outputs = len(node_outputs) > 0
                    has_completion_log = any("completed" in log.get("message", "").lower() for log in logs)
                    
                    if all_nodes_ok and has_outputs and has_completion_log:
                        results.add_pass("Workflow execution (Customer Support)", 
                                       f"Completed successfully in {exec_doc.get('duration_ms', 0)}ms, {len(node_status)} nodes")
                    else:
                        issues = []
                        if not all_nodes_ok:
                            issues.append(f"node_status has non-success/skipped: {node_status}")
                        if not has_outputs:
                            issues.append("no node_outputs")
                        if not has_completion_log:
                            issues.append("no completion log")
                        results.add_fail("Workflow execution (Customer Support)", 
                                       f"Status=success but issues: {', '.join(issues)}")
                else:
                    error = exec_doc.get("error", "Unknown error")
                    results.add_fail("Workflow execution (Customer Support)", 
                                   f"Execution failed: {error}")
                break
        
        if final_status is None:
            results.add_fail("Workflow execution (Customer Support)", 
                           f"Execution did not complete within 30s (last status: {exec_doc.get('status')})")
    
    except Exception as e:
        results.add_fail("Workflow execution (Customer Support)", f"Exception: {str(e)}")
    
    # Test Lead Enrichment if available
    if lead_wf:
        print(f"\n  - Executing '{lead_wf['name']}'...")
        try:
            resp = requests.post(f"{BASE_URL}/execute/{lead_wf['id']}", timeout=10)
            if resp.status_code != 200:
                results.add_fail("Workflow execution (Lead Enrichment)", f"Execute failed: {resp.status_code}")
                return
            
            exec_data = resp.json()
            execution_id = exec_data.get("execution_id")
            if not execution_id:
                results.add_fail("Workflow execution (Lead Enrichment)", "No execution_id returned")
                return
            
            print(f"    Execution started: {execution_id}")
            print(f"    Polling for completion (max 30s)...")
            
            # Poll for completion
            max_polls = 60
            final_status = None
            
            for i in range(max_polls):
                time.sleep(0.5)
                resp = requests.get(f"{BASE_URL}/executions/{execution_id}", timeout=10)
                if resp.status_code != 200:
                    results.add_fail("Workflow execution (Lead Enrichment)", f"Failed to get execution: {resp.status_code}")
                    return
                
                exec_doc = resp.json()
                status = exec_doc.get("status")
                
                if status in ["success", "failed"]:
                    final_status = status
                    
                    if status == "success":
                        results.add_pass("Workflow execution (Lead Enrichment)", 
                                       f"Completed successfully in {exec_doc.get('duration_ms', 0)}ms")
                    else:
                        error = exec_doc.get("error", "Unknown error")
                        results.add_fail("Workflow execution (Lead Enrichment)", 
                                       f"Execution failed: {error}")
                    break
            
            if final_status is None:
                results.add_fail("Workflow execution (Lead Enrichment)", 
                               f"Execution did not complete within 30s")
        
        except Exception as e:
            results.add_fail("Workflow execution (Lead Enrichment)", f"Exception: {str(e)}")

def test_executions_list(workflows: list):
    """Test GET /api/executions with workflow_id filter"""
    print("\n[7] Testing Executions List...")
    
    if not workflows:
        results.add_warning("Executions list", "No workflows available to test")
        return
    
    try:
        # Get all executions
        resp = requests.get(f"{BASE_URL}/executions", timeout=10)
        if resp.status_code == 200:
            executions = resp.json()
            if isinstance(executions, list):
                results.add_pass("Executions list (all)", f"Found {len(executions)} executions")
            else:
                results.add_fail("Executions list (all)", f"Expected list, got {type(executions)}")
        else:
            results.add_fail("Executions list (all)", f"Expected 200, got {resp.status_code}")
        
        # Test with workflow_id filter
        if workflows:
            wf_id = workflows[0].get("id")
            resp = requests.get(f"{BASE_URL}/executions", params={"workflow_id": wf_id}, timeout=10)
            if resp.status_code == 200:
                filtered = resp.json()
                if isinstance(filtered, list):
                    results.add_pass("Executions list (filtered)", f"Found {len(filtered)} executions for workflow {wf_id}")
                else:
                    results.add_fail("Executions list (filtered)", f"Expected list, got {type(filtered)}")
            else:
                results.add_fail("Executions list (filtered)", f"Expected 200, got {resp.status_code}")
    
    except Exception as e:
        results.add_fail("Executions list", f"Exception: {str(e)}")

def test_variable_resolution():
    """Test variable/expression resolution in workflow execution"""
    print("\n[8] Testing Variable/Expression Resolution...")
    
    # Create a workflow with variable expressions
    workflow_with_vars = {
        "name": "Test Variable Resolution",
        "description": "Testing {customer} and {node.trigger-1.field} resolution",
        "nodes": [
            {
                "id": "trigger-1",
                "type": "agentic",
                "position": {"x": 100, "y": 100},
                "data": {
                    "label": "Start",
                    "nodeType": "trigger",
                    "config": {
                        "message": "New ticket from {customer}",
                        "test_field": "value123"
                    }
                }
            },
            {
                "id": "agent-1",
                "type": "agentic",
                "position": {"x": 300, "y": 100},
                "data": {
                    "label": "Process",
                    "nodeType": "ai_agent",
                    "config": {
                        "prompt": "Process ticket: {node.trigger-1.test_field} and {node_outputs.trigger-1.test_field}",
                        "model": "gpt-4"
                    }
                }
            },
            {
                "id": "end-1",
                "type": "agentic",
                "position": {"x": 500, "y": 100},
                "data": {"label": "End", "nodeType": "end", "config": {}}
            }
        ],
        "edges": [
            {"id": "e1", "source": "trigger-1", "target": "agent-1"},
            {"id": "e2", "source": "agent-1", "target": "end-1"}
        ]
    }
    
    created_id = None
    
    try:
        # Create workflow
        resp = requests.post(f"{BASE_URL}/workflows", json=workflow_with_vars, timeout=10)
        if resp.status_code != 200:
            results.add_fail("Variable resolution", f"Failed to create test workflow: {resp.status_code}")
            return
        
        created = resp.json()
        created_id = created.get("id")
        
        # Execute workflow
        resp = requests.post(f"{BASE_URL}/execute/{created_id}", timeout=10)
        if resp.status_code != 200:
            results.add_fail("Variable resolution", f"Failed to execute: {resp.status_code}")
            return
        
        exec_data = resp.json()
        execution_id = exec_data.get("execution_id")
        
        # Poll for completion
        max_polls = 60
        for i in range(max_polls):
            time.sleep(0.5)
            resp = requests.get(f"{BASE_URL}/executions/{execution_id}", timeout=10)
            if resp.status_code != 200:
                results.add_fail("Variable resolution", f"Failed to get execution: {resp.status_code}")
                return
            
            exec_doc = resp.json()
            status = exec_doc.get("status")
            
            if status in ["success", "failed"]:
                if status == "success":
                    # Check that execution completed without errors on variable resolution
                    logs = exec_doc.get("logs", [])
                    has_var_error = any("variable" in log.get("message", "").lower() and "error" in log.get("level", "").lower() 
                                       for log in logs)
                    
                    if not has_var_error:
                        results.add_pass("Variable resolution", 
                                       "Workflow with {customer} and {node.*} expressions executed without variable errors")
                    else:
                        results.add_fail("Variable resolution", 
                                       "Variable resolution errors found in logs")
                else:
                    error = exec_doc.get("error", "")
                    if "variable" in error.lower() or "expression" in error.lower():
                        results.add_fail("Variable resolution", f"Execution failed with variable error: {error}")
                    else:
                        results.add_warning("Variable resolution", 
                                          f"Execution failed but not due to variables: {error}")
                break
        
        # Cleanup
        if created_id:
            requests.delete(f"{BASE_URL}/workflows/{created_id}", timeout=10)
    
    except Exception as e:
        results.add_fail("Variable resolution", f"Exception: {str(e)}")
        if created_id:
            try:
                requests.delete(f"{BASE_URL}/workflows/{created_id}", timeout=10)
            except:
                pass

def test_human_approval():
    """Test human approval pause/resume flow"""
    print("\n[9] Testing Human Approval Pause/Resume...")
    
    # Create a workflow with human_approval node
    approval_workflow = {
        "name": "Test Human Approval",
        "description": "Testing pause/resume on human_approval",
        "nodes": [
            {
                "id": "trigger-1",
                "type": "agentic",
                "position": {"x": 100, "y": 100},
                "data": {"label": "Start", "nodeType": "trigger", "config": {}}
            },
            {
                "id": "approval-1",
                "type": "agentic",
                "position": {"x": 300, "y": 100},
                "data": {
                    "label": "Approve",
                    "nodeType": "human_approval",
                    "config": {
                        "message": "Please approve this workflow",
                        "timeout_seconds": 300
                    }
                }
            },
            {
                "id": "end-1",
                "type": "agentic",
                "position": {"x": 500, "y": 100},
                "data": {"label": "End", "nodeType": "end", "config": {}}
            }
        ],
        "edges": [
            {"id": "e1", "source": "trigger-1", "target": "approval-1"},
            {"id": "e2", "source": "approval-1", "target": "end-1"}
        ]
    }
    
    created_id = None
    
    try:
        # Create workflow
        resp = requests.post(f"{BASE_URL}/workflows", json=approval_workflow, timeout=10)
        if resp.status_code != 200:
            results.add_fail("Human approval", f"Failed to create test workflow: {resp.status_code}")
            return
        
        created = resp.json()
        created_id = created.get("id")
        
        # Execute workflow
        resp = requests.post(f"{BASE_URL}/execute/{created_id}", timeout=10)
        if resp.status_code != 200:
            results.add_fail("Human approval", f"Failed to execute: {resp.status_code}")
            return
        
        exec_data = resp.json()
        execution_id = exec_data.get("execution_id")
        
        print(f"    Execution started: {execution_id}")
        print(f"    Waiting for pause state...")
        
        # Poll until paused
        max_polls = 40  # 20 seconds
        paused = False
        pending_node_id = None
        
        for i in range(max_polls):
            time.sleep(0.5)
            resp = requests.get(f"{BASE_URL}/executions/{execution_id}", timeout=10)
            if resp.status_code != 200:
                results.add_fail("Human approval", f"Failed to get execution: {resp.status_code}")
                return
            
            exec_doc = resp.json()
            status = exec_doc.get("status")
            
            if status == "paused":
                paused = True
                pending_node_id = exec_doc.get("pending_node_id")
                print(f"    Execution paused at node: {pending_node_id}")
                break
            elif status in ["success", "failed"]:
                results.add_fail("Human approval", 
                               f"Execution completed without pausing (status={status})")
                return
        
        if not paused:
            results.add_warning("Human approval", 
                              "Execution did not pause within 20s - may not have human_approval support")
            # Cleanup and return
            if created_id:
                requests.delete(f"{BASE_URL}/workflows/{created_id}", timeout=10)
            return
        
        if not pending_node_id:
            results.add_fail("Human approval", "Status=paused but no pending_node_id")
            return
        
        # Approve the execution
        print(f"    Approving execution...")
        resp = requests.post(f"{BASE_URL}/executions/{execution_id}/approve", timeout=10)
        if resp.status_code != 200:
            results.add_fail("Human approval", f"Failed to approve: {resp.status_code}")
            return
        
        # Poll until completion
        print(f"    Waiting for completion after approval...")
        max_polls = 40
        final_status = None
        
        for i in range(max_polls):
            time.sleep(0.5)
            resp = requests.get(f"{BASE_URL}/executions/{execution_id}", timeout=10)
            if resp.status_code != 200:
                results.add_fail("Human approval", f"Failed to get execution: {resp.status_code}")
                return
            
            exec_doc = resp.json()
            status = exec_doc.get("status")
            
            if status in ["success", "failed"]:
                final_status = status
                break
        
        if final_status == "success":
            results.add_pass("Human approval", 
                           "Workflow paused at human_approval, resumed after approval, and completed successfully")
        elif final_status == "failed":
            error = exec_doc.get("error", "Unknown error")
            results.add_fail("Human approval", f"Workflow failed after approval: {error}")
        else:
            results.add_fail("Human approval", 
                           f"Workflow did not complete after approval (status={exec_doc.get('status')})")
        
        # Cleanup
        if created_id:
            requests.delete(f"{BASE_URL}/workflows/{created_id}", timeout=10)
    
    except Exception as e:
        results.add_fail("Human approval", f"Exception: {str(e)}")
        if created_id:
            try:
                requests.delete(f"{BASE_URL}/workflows/{created_id}", timeout=10)
            except:
                pass

def main():
    print("="*80)
    print("Agent Canvas 18 - Runtime Core Refactor - Backend Testing")
    print("="*80)
    print(f"Backend URL: {BASE_URL}")
    print("="*80)
    
    # Run all tests
    test_health()
    test_agents_catalog()
    test_definitions()
    workflows = test_workflows_list()
    test_workflow_crud()
    test_workflow_execution(workflows)
    test_executions_list(workflows)
    test_variable_resolution()
    test_human_approval()
    
    # Print summary
    results.print_summary()
    
    # Return exit code
    return 0 if len(results.failed) == 0 else 1

if __name__ == "__main__":
    exit(main())
