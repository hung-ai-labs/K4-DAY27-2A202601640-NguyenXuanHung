"""CLI demonstration of starting and resuming the workflow."""

from uuid import uuid4

from graph import graph, initial_state


def main() -> None:
    config = {"configurable": {"thread_id": uuid4().hex}}
    graph.invoke(initial_state("CUST_HIGH"), config)
    print("Paused before:", graph.get_state(config).next)
    graph.update_state(
        config, {"human_decision": "approve", "reviewer_id": "cli_operator"}
    )
    graph.invoke(None, config)
    print("Final state:", graph.get_state(config).values)


if __name__ == "__main__":
    main()
