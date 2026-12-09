
from research import get_stock_research
from agents import run_analysis_agents

print("Fetching market data...")
research = get_stock_research("RELIANCE.NS")

print("\nRunning AEGIS analysts...")
reports = run_analysis_agents(research)

for agent, report in reports.items():
    print("\n" + "=" * 60)
    print(agent.upper())
    print("=" * 60)
    print(report)

print("\nAEGIS FOUR-AGENT TEST COMPLETED!")
