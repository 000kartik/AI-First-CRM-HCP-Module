from langgraph.graph import StateGraph
from agent.state import AgentState
from agent.nodes import nodes


def route_after_sentiment(state):
    return "hcp_context_node" if state.get("current_tool") in {"log", "edit", "enrich"} else "responder"


graph = StateGraph(AgentState)

graph.add_node("router", nodes["router"])
graph.add_node("log_node", nodes["log_node"])
graph.add_node("edit_node", nodes["edit_node"])
graph.add_node("search_node", nodes["search_node"])
graph.add_node("hcp_context_node", nodes["hcp_context_node"])
graph.add_node("followup_node", nodes["followup_node"])
graph.add_node("sentiment_node", nodes["sentiment_node"])
graph.add_node("compliance_node", nodes["compliance_node"])
graph.add_node("recommendation_node", nodes["recommendation_node"])
graph.add_node("responder", nodes["responder"])

graph.set_entry_point("router")

graph.add_conditional_edges(
    "router",
    lambda state: state.get("current_tool"),
    {
        "log": "log_node",
        "edit": "edit_node",
        "search": "search_node",
        "followup": "followup_node",
        "sentiment": "sentiment_node",
        "enrich": "hcp_context_node",
        "unknown": "responder",
    },
)

graph.add_edge("log_node", "sentiment_node")
graph.add_edge("edit_node", "responder")
graph.add_edge("search_node", "responder")
graph.add_conditional_edges(
    "sentiment_node",
    route_after_sentiment,
    {
        "hcp_context_node": "hcp_context_node",
        "responder": "responder",
    },
)
graph.add_edge("hcp_context_node", "compliance_node")
graph.add_edge("compliance_node", "recommendation_node")
graph.add_edge("recommendation_node", "responder")
graph.add_edge("followup_node", "responder")

app = graph.compile()
