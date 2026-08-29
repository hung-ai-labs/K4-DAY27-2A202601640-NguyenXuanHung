"""Streamlit human-approval interface for the LangGraph workflow."""

from uuid import uuid4

import streamlit as st

from graph import CONFIDENCE_THRESHOLD, graph, initial_state

st.set_page_config(page_title="Churn Risk HITL", layout="centered")
st.title("Customer Churn Risk – Human Review")
st.caption(f"Auto-execution confidence threshold: {CONFIDENCE_THRESHOLD:.0%}")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = uuid4().hex

customer = st.selectbox(
    "Customer", ["CUST_HIGH", "CUST_NORMAL", "CUST_LOW_CONF"]
)

if st.button("Run Agent", type="primary"):
    st.session_state.thread_id = uuid4().hex
    run_config = {"configurable": {"thread_id": st.session_state.thread_id}}
    graph.invoke(initial_state(customer), run_config)

config = {"configurable": {"thread_id": st.session_state.thread_id}}
snapshot = graph.get_state(config)

if snapshot and snapshot.values:
    data = snapshot.values
    st.subheader("Agent result")
    st.write("Customer:", data.get("customer_id"))
    st.write("Proposed action:", data.get("proposed_action"))
    st.write("Confidence:", f"{data.get('confidence_score', 0):.0%}")
    st.write("Reason:", data.get("reasoning"))

    if "execute_high_risk_action" in snapshot.next:
        st.warning("Execution is paused and requires human approval.")
        reviewer = st.text_input("Reviewer ID", value="operator_01")
        decision = st.radio(
            "Decision", ["approve", "reject", "edit"], horizontal=True
        )
        edited_action = st.text_input(
            "Edited action",
            value=data.get("proposed_action", ""),
            disabled=decision != "edit",
        )
        if st.button("Submit review"):
            if not reviewer.strip():
                st.error("Reviewer ID is required.")
            elif decision == "edit" and not edited_action.strip():
                st.error("Edited action cannot be empty.")
            else:
                update = {"human_decision": decision, "reviewer_id": reviewer.strip()}
                if decision == "edit":
                    update["edited_action"] = edited_action.strip()
                graph.update_state(config, update)
                graph.invoke(None, config)
                st.success("Review recorded and workflow resumed.")
                st.rerun()
    else:
        status = data.get("execution_status")
        if status == "rejected":
            st.error("Action rejected; nothing was executed.")
        elif status:
            st.success(f"Workflow complete: {status.replace('_', ' ')}.")
