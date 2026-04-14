from neo4j import GraphDatabase
from dotenv import load_dotenv
import os

load_dotenv()

# ── Owner credentials — fallback only, never exposed to UI ──
_OWNER_URI  = os.getenv("NEO4J_URI", "")
_OWNER_USER = os.getenv("NEO4J_USERNAME", "neo4j")
_OWNER_PASS = os.getenv("NEO4J_PASSWORD", "")

GLOBAL_SPEND_CAP = 1.00  # USD


def get_driver(uri=None, username=None, password=None):
    """
    Returns a Neo4j driver.
    If credentials are provided (customer mode), use those.
    Otherwise fall back to owner credentials from secrets.
    """
    uri      = uri      or _OWNER_URI
    username = username or _OWNER_USER
    password = password or _OWNER_PASS
    return GraphDatabase.driver(uri, auth=(username, password))


def test_connection(uri=None, username=None, password=None):
    try:
        driver = get_driver(uri, username, password)
        driver.verify_connectivity()
        print("✅ Connected to Neo4j successfully!")
        driver.close()
        return True
    except Exception as e:
        print(f"❌ Connection failed: {str(e)}")
        return False


# ── Global spend tracking ────────────────────────────────
# Always uses owner DB for spend tracking regardless of customer creds

def get_global_spend() -> float:
    driver = get_driver()
    try:
        with driver.session() as session:
            result = session.run("""
                MERGE (g:GlobalConfig {id: 'spend_tracker'})
                ON CREATE SET g.total_spend = 0.0
                RETURN g.total_spend AS spend
            """)
            return float(result.single()["spend"])
    except Exception:
        return 0.0
    finally:
        driver.close()


def add_global_spend(amount: float):
    driver = get_driver()
    try:
        with driver.session() as session:
            session.run("""
                MERGE (g:GlobalConfig {id: 'spend_tracker'})
                ON CREATE SET g.total_spend = 0.0
                SET g.total_spend = g.total_spend + $amount
            """, amount=amount)
    except Exception as e:
        print(f"Spend update failed: {e}")
    finally:
        driver.close()


def is_cap_reached() -> bool:
    return get_global_spend() >= GLOBAL_SPEND_CAP


# ── Graph write ──────────────────────────────────────────

def write_to_graph(entities: dict, uri=None, username=None, password=None):
    driver = get_driver(uri, username, password)
    with driver.session() as session:
        company  = entities.get("company", "Unknown")
        industry = entities.get("industry", "")

        session.run("MERGE (c:Company {name: $name})", name=company)

        if industry:
            session.run("""
                MERGE (i:Industry {name: $industry})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:BELONGS_TO]->(i)
            """, industry=industry, company=company)

        for tool in entities.get("tools", []):
            session.run("""
                MERGE (t:Tool {name: $tool})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:USES_TOOL]->(t)
            """, tool=tool, company=company)

        for stakeholder in entities.get("stakeholders", []):
            session.run("""
                MERGE (s:Stakeholder {name: $stakeholder})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:HAS_STAKEHOLDER]->(s)
            """, stakeholder=stakeholder, company=company)

        for pain in entities.get("pain_points", []):
            session.run("""
                MERGE (p:PainPoint {name: $pain})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:HAS_PAIN]->(p)
            """, pain=pain, company=company)

        for usecase in entities.get("use_cases", []):
            session.run("""
                MERGE (u:UseCase {name: $usecase})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:FITS_USECASE]->(u)
            """, usecase=usecase, company=company)

        for competitor in entities.get("competitors", []):
            session.run("""
                MERGE (comp:Competitor {name: $competitor})
                MERGE (c:Company {name: $company})
                MERGE (c)-[:COMPETES_WITH]->(comp)
            """, competitor=competitor, company=company)

    driver.close()
    print(f"✅ Graph updated for {company}")


# ── Graph read ───────────────────────────────────────────

def read_graph(uri=None, username=None, password=None):
    driver = get_driver(uri, username, password)
    nodes  = []
    edges  = []
    with driver.session() as session:
        result = session.run(
            "MATCH (n) WHERE NOT n:GlobalConfig "
            "RETURN n, labels(n) as labels"
        )
        for record in result:
            node  = record["n"]
            label = record["labels"][0] if record["labels"] else "Unknown"
            nodes.append({
                "id":    node.element_id,
                "name":  node.get("name", "Unknown"),
                "label": label
            })
        result = session.run(
            "MATCH (a)-[r]->(b) "
            "WHERE NOT a:GlobalConfig AND NOT b:GlobalConfig "
            "RETURN a, b, type(r) as rel_type"
        )
        for record in result:
            edges.append({
                "source": record["a"].element_id,
                "target": record["b"].element_id,
                "type":   record["rel_type"]
            })
    driver.close()
    return nodes, edges


def run_cypher(query: str, uri=None, username=None, password=None) -> list:
    driver  = get_driver(uri, username, password)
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


def get_graph_stats(uri=None, username=None, password=None) -> dict:
    driver = get_driver(uri, username, password)
    stats  = {}
    with driver.session() as session:
        for label in ["Company", "Tool", "PainPoint", "UseCase",
                      "Stakeholder", "Industry", "Competitor"]:
            count = session.run(
                f"MATCH (n:{label}) RETURN count(n) as count"
            ).single()["count"]
            stats[label] = count
    driver.close()
    return stats


if __name__ == "__main__":
    test_connection()
