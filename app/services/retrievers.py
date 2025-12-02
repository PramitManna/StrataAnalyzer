from typing import List, Dict
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage

# Hardcoded retrieval queries per category
RETRIEVAL_QUERIES = {
    "building_overview": [
        "What is the strata plan number and building name?",
        "What is the complete address including city, province, and postal code?",
        "How many units and floors are in the building? What type of building is it?",
        "When was the building constructed or built?"
    ],
    "insurance": [
        "What is the strata insurance deductible amount for owners?",
        "What are the insurance chargeback and deductible policies?",
        "What are the building insurance policy coverage limits?",
        "What warranty requirements or conditions exist?"
    ],
    "financials": [
        "What is the total operating budget and annual expenses?",
        "What is the current reserve fund balance?",
        "What is the monthly strata fee and reserve contribution?",
        "Have there been any strata fee increases? What is the history?",
        "Are there any special levies or assessments planned or approved?"
    ],
    "reserve_forecast": [
        "What major capital projects are planned in the reserve fund study?",
        "What are the projected costs for future building projects?",
        "When is balcony replacement planned and what is the estimated cost?",
        "Are plumbing or re-piping upgrades planned? When and what cost?",
        "When is roof replacement scheduled and what is the timeline?"
    ],
    "bylaws": [
        "What are the rules for pets? What pets are allowed and what are the restrictions?",
        "What are the rules about smoking? Where is smoking allowed or prohibited?",
        "What are the rental and tenancy rules? Can owners rent their units?",
        "What are the short-term rental and Airbnb rules?",
        "What are the move-in and move-out fees and procedures?",
        "What are the BBQ and balcony use rules?"
    ],
    "minutes_issues": [
        "Are there any water leak or water damage issues mentioned?",
        "Is there parkade flooding or water ingress problems?",
        "What is the roof maintenance and cleaning schedule?",
        "Is plumbing re-piping needed or planned?",
        "Are there any structural issues with retaining walls or foundations?",
        "Is elevator repair or modernization needed?",
        "Are there any legal issues, disputes, or tribunal cases?",
        "Are there security concerns or garage door problems?"
    ],
    "depreciation": [
        "What is the remaining useful life of major building components?",
        "What are the replacement cost estimates from the depreciation report?",
        "When does balcony waterproofing or membrane replacement need to happen?",
        "What is the current condition rating of the roof?"
    ],
    "climate_risk": [
        "What is the climate risk score or assessment for this location?",
        "What is the wildfire risk level for this area?",
        "What is the extreme heat risk assessment?"
    ]
}

def get_vector_store(persist_directory="db_chroma"):
    """Load the vector store"""
    embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")
    vectorstore = Chroma(
        persist_directory=persist_directory,
        embedding_function=embedding_model,
        collection_metadata={"hnsw:space": "cosine"}
    )
    return vectorstore

def build_category_retriever(vectordb, category: str, k: int = 5):
    """
    Build a smart retriever for a specific category using similarity search.
    Simplified version without advanced retrievers for compatibility.
    """
    # Return basic similarity retriever
    return vectordb.as_retriever(search_type="similarity", search_kwargs={"k": k})

def retrieve_category_insights(category: str, persist_directory: str = "db_chroma", k: int = 5):
    """
    Retrieve all insights for a specific category using predefined queries
    """
    if category not in RETRIEVAL_QUERIES:
        raise ValueError(f"Unknown category: {category}")
    
    vectordb = get_vector_store(persist_directory)
    retriever = build_category_retriever(vectordb, category, k=k)
    
    queries = RETRIEVAL_QUERIES[category]
    results = {}
    
    for query in queries:
        try:
            docs = retriever.invoke(query)  # Changed from get_relevant_documents
            # Combine document content
            content = "\n".join([doc.page_content for doc in docs[:3]])  # Top 3 results
            results[query] = content if content else "No information found"
        except Exception as e:
            results[query] = f"Error retrieving: {str(e)}"
    
    return results
