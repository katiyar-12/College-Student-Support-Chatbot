from langchain.chat_models import init_chat_model 
from langgraph.graph.message import add_messages 
from dotenv import load_dotenv 

from langchain.messages import AIMessage , SystemMessage , HumanMessage 
load_dotenv() 
# creating model 
model = init_chat_model(
    "groq:openai/gpt-oss-20b" ,
    max_retries=10,  # Increase for unreliable networks (default: 6)
    timeout=120,  # Seconds; increase for slow connections
    temperature=0.1 
)



# creating the pdf retriever 
# a = load the pdf 
# b = convert to doc 
# c = divide in chunks 
# d = embed them 
# e = pass to vector store (embed + orig.) 
 
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from sentence_transformers import SentenceTransformer
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)
from typing import TypedDict , Annotated


class StatePipeline(TypedDict) : 
    programme : str 
    messages : Annotated[list , add_messages]
    query_type : str 
    retrieved_text : str 


def classification_node(state : StatePipeline) : 

    query = state["messages"][-1].content
    programme = state["programme"] 

    f"""You are a helpful ai assistant for {programme} students"""
    
    prompt = f"""
        You are a query classification assistant for a college student support system.

        Student's programme: {programme}

        Classify the student's query into exactly ONE category:

        1. fee
        - College tuition fees, semester fees, examination fees, and admission fees.
        - Fee payment deadlines, late fees, refunds, and fee-related scholarships.
        - Course-wise or semester-wise fee details.

        2. academic
        - College rules, regulations, and academic policies.
        - Attendance requirements, examination rules, and eligibility criteria.
        - Leave policies, grading, promotion rules, and student discipline.
        - Student conduct and institutional regulations.

        3. general
        - Subject-related doubts and general educational questions.
        - Programming questions, career guidance, and general knowledge.
        - Any query unrelated to college fees or institutional policies.

        CLASSIFICATION RULES:

        - Classify according to the actual intent of the query, not individual keywords.
        - Fee-related queries must be classified as fee.
        - College rules and policy-related queries must be classified as academic.
        - All other queries must be classified as general.
        - The student's programme does not change the classification.
        - Select exactly one category.
        - Do not explain your decision.
        - Do not return JSON, punctuation, or additional text.

        OUTPUT:
        Return exactly one of these words:
        fee
        academic
        general

        Student query: {query}
    """



    response = model.invoke(prompt) 

    return {"query_type" : response.content.strip().lower() } 


from langchain_huggingface import HuggingFaceEmbeddings

def build_retriever(path) :

    loader = PyPDFLoader(path)
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=50,
    )

    chunks = splitter.split_documents(docs)

    vectorStor = FAISS.from_documents(chunks , embedding_model)

    return vectorStor.as_retriever(search_kwargs= {"k" : 4}) 


academic_retriever = build_retriever("academics_handbook.pdf")
fee_retriever = build_retriever("fee_structure.pdf")


def academic_node(state : StatePipeline) : 
    """extracts info from academic pdf """
    query = state["messages"][-1].content

    docs = academic_retriever.invoke(query) 

    document = "\n\n".join([doc.page_content for doc in docs])

    return {"retrieved_text" : document } 



def fee_node(state : StatePipeline) : 
    """extracts info from fee pdf """


    query = state["messages"][-1].content

    
    docs = fee_retriever.invoke(query) 

    document = "\n\n".join([doc.page_content for doc in docs])

    return {"retrieved_text" : document } 


def general_node(state : StatePipeline) : 
    "answers general info for student" 

    return {"retrieved_text" : "NO RETRIVEL NEEDED"} 



def final_node(state : StatePipeline) : 
    """generates the final answer personalized for the student"""

    programme =  state["programme"]
    query = state["messages"][-1].content

    retrieved_text = state["retrieved_text"]

    if retrieved_text == "NO RETRIVEL NEEDED" : 
        prompt = f"""
            You are a helpful AI assistant for {programme} students.
            Answer the student's query clearly, accurately, and in simple language. Explain concepts step by step when needed. Keep the answer relevant to the student's question and avoid unnecessary information.
            If the question is unclear, ask for clarification.

            query is {query}
        """
        response = model.invoke(prompt) 

        return {"messages" : [AIMessage(content=response.content.strip())]}
    else :

        prompt = f"""
        
            You are a context-based question answering assistant.

            Answer the student's query using ONLY the information provided in the context.

            Instructions:
            - Carefully understand the student's query.
            - Extract the relevant information from the context.
            - Provide a clear, accurate, and concise answer.
            - Do not invent or assume information.
            - If the answer is not available in the context, clearly state that the provided documents do not contain the required information.

            Context:
            {retrieved_text}

            Student Query:
            {query}

            Answer:

        """

        response = model.invoke(prompt) 

        return {"messages" : [AIMessage(response.content.strip())]}


from langgraph.graph import StateGraph, START, END


builder = StateGraph(StatePipeline )


builder.add_node("classify", classification_node)
builder.add_node("academic", academic_node)
builder.add_node("fee", fee_node)
builder.add_node("general", general_node)

builder.add_node("final", final_node) 

def router(state : StatePipeline) : 

    if state["query_type"] == "fee" : 
        return "fee"
    elif  state["query_type"] == "academic" : 
        return "academic"
    else : 
        return "general"
    

builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", router )

builder.add_edge("academic", "final")
builder.add_edge("fee", "final")
builder.add_edge("general", "final")
builder.add_edge("final", END) 

app = builder.compile() 


programme = ""

course = int(input("Enter Your Programme 1 , 2 , 3 : "))
if course == 1 : 
    programme = "BBA" 
        
elif course == 2 : 
    programme = "BSC" 
elif course == 3 : 
    programme = "BCOM (H)" 


while True and programme != "" : 
    query = input("YOU : ")
    result = app.invoke(
       { "programme" : programme , 
        "messages" : [HumanMessage(query)]}
    )

    print("AI : " , result["messages"][-1].content )