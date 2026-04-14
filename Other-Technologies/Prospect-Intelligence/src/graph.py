import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from prompts import BRIEF_PROMPT, EXTRACTION_PROMPT, CYPHER_PROMPT, ANSWER_PROMPT
from graph import write_to_graph, read_graph, run_cypher, get_graph_stats

from neo4j import GraphDatabase
from dotenv import load_dotenv
import os

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")


def get_driver():
    return GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))


def test_connection():
    try:
        driver = get_driver()
        driver.verify_connectivity()
        print("✅ Connected to Neo4j successfully!")
        driver.close()
        return True
    except Exception as e:
        print(f"❌ Connection failed: {str(e)}")
        return False


def write_to_graph(entities: dict):
    driver = get_driver()
    with driver.session() as session:
        company = entities.get("company", "Unknown")
        industry = entities.get("industry", "")

        session.run("MERGE (c:Company {name: $name})", name=company)

        if industry:
            session.run(
                """
                MERGE (i:Industry {name: $industry})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:BELONGS_TO]->(i)
                """,
                industry=industry, company=company
            )

        for tool in entities.get("tools", []):
            session.run(
                """
                MERGE (t:Tool {name: $tool})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:USES_TOOL]->(t)
                """,
                tool=tool, company=company
            )

        for stakeholder in entities.get("stakeholders", []):
            session.run(
                """
                MERGE (s:Stakeholder {name: $stakeholder})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:HAS_STAKEHOLDER]->(s)
                """,
                stakeholder=stakeholder, company=company
            )

        for pain in entities.get("pain_points", []):
            session.run(
                """
                MERGE (p:PainPoint {name: $pain})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:HAS_PAIN]->(p)
                """,
                pain=pain, company=company
            )

        for usecase in entities.get("use_cases", []):
            session.run(
                """
                MERGE (u:UseCase {name: $usecase})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:FITS_USECASE]->(u)
                """,
                usecase=usecase, company=company
            )

        for competitor in entities.get("competitors", []):
            session.run(
                """
                MERGE (comp:Competitor {name: $competitor})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:COMPETES_WITH]->(comp)
                """,
                competitor=competitor, company=company
            )

    driver.close()
    print(f"✅ Graph updated for {company}")


def read_graph():
    driver = get_driver()
    nodes = []
    edges = []

    with driver.session() as session:
        result = session.run("MATCH (n) RETURN n, labels(n) as labels")
        for record in result:
            node = record["n"]
            label = record["labels"][0] if record["labels"] else "Unknown"
            nodes.append({
                "id": node.element_id,
                "name": node.get("name", "Unknown"),
                "label": label
            })

        result = session.run(
            "MATCH (a)-[r]->(b) RETURN a, b, type(r) as rel_type"
        )
        for record in result:
            edges.append({
                "source": record["a"].element_id,
                "target": record["b"].element_id,
                "type": record["rel_type"]
            })

    driver.close()
    return nodes, edges


def run_cypher(query: str) -> list:
    driver = get_driver()
    results = []
    try:
        with driver.session() as session:
            result = session.run(query)
            for record in result:
                results.append(dict(record))
    except Exception as e:
        results = [{"error": str(e)}]
    finally:
        driver.close()
    return results


def get_graph_stats() -> dict:
    driver = get_driver()
    stats = {}
    with driver.session() as session:
        for label in ["Company", "Tool", "PainPoint", "UseCase",
                      "Stakeholder", "Industry", "Competitor"]:
            count = session.run(
                f"MATCH (n:{label}) RETURN count(n) as count"
            ).single()["count"]
            stats[label] = count
    driver.close()
    return stats
