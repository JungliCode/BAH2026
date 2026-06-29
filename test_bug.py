from src.analysis.gatekeeper import GatekeeperAnalyser
from src.services.graph_service import GraphService
import networkx as nx
import asyncio

async def run():
    gs = GraphService()
    await gs.load()
    bbox = (77.58, 12.97, 77.59, 12.98)
    try:
        nodes = gs.get_critical_nodes(top_n=10, bbox=bbox)
        print("Success:", len(nodes))
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run())
