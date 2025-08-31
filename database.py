from py2neo import Graph

# --- IMPORTANT ---
# Yahan apna naya password daalein jo aapne Neo4j Desktop mein banaya tha
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "saurabh123" # <-- YAHAN APNA PASSWORD DAALEIN

try:
    graph = Graph(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    graph.run("MATCH (n) RETURN count(n) AS node_count")
    print("✅ Successfully connected to Neo4j database.")
except Exception as e:
    print(f"🔥 Failed to connect to Neo4j. Please check credentials and ensure the database is running.")
    print(f"Error: {e}")
    graph = None

def clear_database():
    """Database se saara data wipe karta hai taaki demo fresh start ho."""
    if graph:
        print("Clearing database...")
        graph.run("MATCH (n) DETACH DELETE n")
        print("Database cleared.")
