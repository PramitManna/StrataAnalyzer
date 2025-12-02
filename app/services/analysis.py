import json
import hashlib
import os
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from app.services.retrievers import RETRIEVAL_QUERIES, retrieve_category_insights

# Cache directory for storing analysis results
CACHE_DIR = "analysis_cache"
os.makedirs(CACHE_DIR, exist_ok=True)

# Required fields per category for structured report generation
CATEGORY_FIELD_MAP = {
    "building_overview": ["strata_plan_number", "building_name", "address", "city", "province",
                          "postal_code", "year_built", "num_units", "num_floors", "building_type"],

    "insurance": ["provider", "policy_limits", "deductibles", "warranty_conditions",
                  "chargeback_policy"],

    "financials": ["operating_budget", "reserve_balance", "reserve_contribution",
                   "maintenance_budget", "insurance_budget", "utilities_budget",
                   "fee_increase_history"],

    "reserve_forecast": ["year", "category", "project_cost", "notes"],

    "bylaws": ["pets", "rentals", "short_term_rentals", "smoking", "bbq", "age_restrictions",
               "move_in_out_fees", "visitor_rules"],

    "minutes_issues": ["issue_category", "description", "date", "cost", "status", "origin",
                       "action_taken"],

    "depreciation": ["component", "condition", "remaining_life", "replacement_cost", "risk"],

    "climate_risk": ["heat", "precipitation", "wind", "wildfire", "region"]
}

SYSTEM_PROMPT = """You are a Strata Document Analyst.
Extract ONLY facts existing in the text. NEVER hallucinate.

Rules:
- Use null if field isn't explicitly available
- If multiple findings exist → return LIST of objects
- Status values: OPEN / COMPLETED / MONITORING
- Add confidence score (0-1)
- Include small citation snippet for transparency
"""

def get_cache_key(persist_directory: str) -> str:
    """Generate a cache key based on the vector store directory"""
    # Use the directory modification time as part of the cache key
    try:
        mtime = os.path.getmtime(persist_directory)
        return hashlib.md5(f"{persist_directory}_{mtime}".encode()).hexdigest()
    except:
        return hashlib.md5(persist_directory.encode()).hexdigest()

def load_cached_analysis(cache_key: str) -> Dict:
    """Load cached analysis if it exists"""
    cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")
    if os.path.exists(cache_file):
        print("📦 Loading cached analysis...")
        with open(cache_file, 'r') as f:
            return json.load(f)
    return None

def save_cached_analysis(cache_key: str, analysis: Dict):
    """Save analysis to cache"""
    cache_file = os.path.join(CACHE_DIR, f"{cache_key}.json")
    with open(cache_file, 'w') as f:
        json.dump(analysis, f, indent=2)
    print(f"💾 Analysis cached to {cache_file}")

def generate_structured_answer(query: str, retrieved_content: str) -> str:
    """
    KEPT SAME NAME ✔
    Generate structured JSON for a single query answer
    """
    if not retrieved_content or retrieved_content.strip() == "":
        return "Information not available in the document"

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    prompt = f"""
{SYSTEM_PROMPT}

Question: {query}

Extract relevant insights in JSON format:
- Include exact figures & dates when present
- Use citations `source_snippet`
- Include confidence score (0 to 1)

CONTENT:
{retrieved_content}

Respond with valid JSON only, no code blocks or markdown.
"""

    response = llm.invoke([HumanMessage(content=prompt)])
    content = response.content.strip()
    
    # Clean up markdown code blocks if present
    if content.startswith('```'):
        # Remove ```json or ``` from start
        content = content.split('\n', 1)[1] if '\n' in content else content[3:]
        # Remove trailing ```
        if content.endswith('```'):
            content = content[:-3]
        content = content.strip()
    
    return content


def analyze_all_categories(persist_directory: str = "db_chroma") -> Dict:
    """
    KEPT SAME NAME ✔
    Main entry: iterate all categories and return structured insights per schema
    """
    # Check cache first
    cache_key = get_cache_key(persist_directory)
    cached_result = load_cached_analysis(cache_key)
    if cached_result:
        print("✅ Returned cached analysis (no processing needed)")
        return cached_result
    
    print("🔍 Starting comprehensive document analysis...\n")

    structured_output = {"categories": {}, "errors": []}

    for category, queries in RETRIEVAL_QUERIES.items():
        print(f"\n📌 Analyzing category: {category}")

        try:
            category_results = {
                "questions_count": len(queries),
                "insights": []
            }

            # retrieve all docs for this category
            retrieved_data = retrieve_category_insights(category, persist_directory, k=6)

            for query, raw_text in retrieved_data.items():
                print(f"   ➤ Processing: {query}")

                structured_answer = generate_structured_answer(query, raw_text)

                try:
                    json_answer = json.loads(structured_answer)
                except:
                    json_answer = {"raw_answer": structured_answer}

                category_results["insights"].append({
                    "question": query,
                    "answer": json_answer
                })

            structured_output["categories"][category] = category_results
            print(f"   ✅ Completed {category}")

        except Exception as e:
            error_message = f"Error in {category}: {str(e)}"
            print(f"   ❌ {error_message}")
            structured_output["errors"].append(error_message)

    print("\n✨ Analysis completed successfully!")
    
    # Add summary statistics
    total_questions = sum(cat_data.get('questions_count', 0) for cat_data in structured_output['categories'].values())
    structured_output['summary'] = {
        'total_categories': len(structured_output['categories']),
        'total_questions': total_questions,
        'errors_count': len(structured_output['errors'])
    }
    
    # Save to cache
    save_cached_analysis(cache_key, structured_output)
    
    return structured_output


def analyze_single_category(category: str, persist_directory: str = "db_chroma") -> Dict:
    """
    KEPT SAME NAME ✔
    Analyze only one category
    """
    if category not in RETRIEVAL_QUERIES:
        return {"error": f"Unknown category: {category}"}

    print(f"🔍 Analyzing category: {category}")

    category_results = {
        "category": category,
        "questions_count": len(RETRIEVAL_QUERIES[category]),
        "insights": []
    }

    try:
        retrieved_data = retrieve_category_insights(category, persist_directory, k=6)

        for query, raw_text in retrieved_data.items():
            structured_answer = generate_structured_answer(query, raw_text)
            try:
                json_answer = json.loads(structured_answer)
            except:
                json_answer = {"raw_answer": structured_answer}

            category_results["insights"].append({
                "question": query,
                "answer": json_answer
            })

        print(f"✅ Completed {category}")

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        category_results["error"] = str(e)

    return category_results
