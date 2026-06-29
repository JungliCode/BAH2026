from src.analysis.gatekeeper import GatekeeperAnalyser
from src.services.graph_service import get_graph_service
import asyncio

async def test():
    gs = await anext(get_graph_service())
    bbox = (77.590, 12.960, 77.600, 12.970)
    print("Graph has nodes:", len(gs.graph))
    nodes = GatekeeperAnalyser(gs.graph).rank(top_n=3, bbox=bbox)
    print("Found nodes:", len(nodes))
    if len(nodes) == 0:
        print("Debugging why 0 nodes:")
        for idx in range(3):
            print("Idx:", idx)

if __name__ == "__main__":
    asyncio.run(test())
