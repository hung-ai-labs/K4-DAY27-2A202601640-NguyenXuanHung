import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import graph as workflow


class WorkflowTests(unittest.TestCase):
    def config(self):
        return {"configurable": {"thread_id": uuid4().hex}}

    def test_route_action(self):
        cases = [
            ("increase_credit_limit", 0.99, "execute_high_risk_action"),
            ("send_email", 0.90, "execute_low_risk_action"),
            ("send_email", 0.82, "execute_high_risk_action"),
        ]
        for action, confidence, expected in cases:
            self.assertEqual(
                workflow.route_action(
                    {"proposed_action": action, "confidence_score": confidence}
                ),
                expected,
            )

    def test_auto_execute_and_all_human_decisions(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            audit_path = Path(temp_dir) / "audit.json"
            audit_path.write_text("[]", encoding="utf-8")
            with patch.object(workflow, "AUDIT_LOG_PATH", audit_path):
                normal_config = self.config()
                workflow.graph.invoke(workflow.initial_state("CUST_NORMAL"), normal_config)
                self.assertEqual(
                    workflow.graph.get_state(normal_config).values["execution_status"],
                    "executed_automatically",
                )

                for decision in ("approve", "reject", "edit"):
                    config = self.config()
                    workflow.graph.invoke(workflow.initial_state("CUST_HIGH"), config)
                    self.assertIn(
                        "execute_high_risk_action", workflow.graph.get_state(config).next
                    )
                    update = {"human_decision": decision, "reviewer_id": "tester"}
                    if decision == "edit":
                        update["edited_action"] = "send_discount_offer"
                    workflow.graph.update_state(config, update)
                    workflow.graph.invoke(None, config)
                    expected = (
                        "rejected" if decision == "reject" else "executed_after_review"
                    )
                    self.assertEqual(
                        workflow.graph.get_state(config).values["execution_status"],
                        expected,
                    )

            logs = json.loads(audit_path.read_text(encoding="utf-8"))
            self.assertEqual(
                [entry["decision"] for entry in logs],
                ["auto_execute", "approve", "reject", "edit"],
            )
            self.assertEqual(logs[-1]["action"], "send_discount_offer")


if __name__ == "__main__":
    unittest.main()
