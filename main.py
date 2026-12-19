from langchain.chat_models import init_chat_model 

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

embedding_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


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


academic_retriever = build_retriever()
fee_retriever = build_retriever()

from typing import TypedDict , Annotated
 
def add_messages() : 
    pass 

class StatePipeline(TypedDict) : 
    programme : str 
    messages : Annotated[list , add_messages]
    query_type : str 
    retrieved_text : str 


def classification_node(state : StatePipeline) : 

    query = state.messages[-1] 
    programme = state.programme 

    prompt = f"""

        You are a query classification assistant for a college student support system.

        The student belong to {programme}.

        Your task is to classify the student's query into exactly ONE of the following categories:

        1. fee
        - Questions related to college fees.
        - Tuition fees, semester fees, examination fees, admission fees.
        - Fee payment deadlines, late fees, refunds, scholarships related to fee payment.
        - Course-wise or semester-wise fee details.

        2. academic
        - Questions related to college rules, regulations, and academic policies.
        - Attendance requirements, examination rules, eligibility criteria.
        - Academic discipline, leave policies, grading, promotion rules.
        - Student conduct and institutional regulations.

        3. general
        - Questions that do not belong to the fee or rule book categories.
        - General educational questions, subject-related doubts, career guidance,
            programming questions, and general knowledge.
        - Any question unrelated to the college fee structure or institutional rules.

        CLASSIFICATION RULES:

        - Understand the actual intent of the student's query.
        - Do not classify based only on individual keywords.
        - If the student asks about fees, return fee.
        - If the student asks about college rules or policies, return rule.
        - If the student asks a general academic or unrelated question, return general.
        - The student's course (BCA, BCom, or BSc) does not change the classification.
        - Return exactly one category.
        - Do not provide explanations.
        - Do not return JSON, punctuation, or additional text.

        OUTPUT FORMAT:

        fee

        OR

        academic

        OR

        general

        query is {query}
    """


    response = model.invoke(prompt) 

    return {"query_type" : response.content.split()} 



def academic_node(state : StatePipeline) : 
    """extracts info from academic pdf """
    query = state.messages[-1] 

    academic_retriever = academic_retriever("academics_handbook.pdf")
    docs = academic_retriever.invoke(query) 

    document = "\n\n".join([doc.page_content for doc in docs])

    return {"retrieved_text" : document } 



def fee_node(state : StatePipeline) : 
    """extracts info from fee pdf """
    query = state.messages[-1] 

    fee_retriever = fee_retriever("fee_structure.pdf")
    docs = fee_retriever.invoke(query) 

    document = "\n\n".join([doc.page_content for doc in docs])

    return {"retrieved_text" : document } 


def general_node(state : StatePipeline) : 
    "answers general info for student" 

    return {"retrieved_text" : "NO RETRIVEL NEEDED"} 



def final_node(state : StatePipeline) : 
    """generates the final answer personalized for the student"""

    programme =  state.get(programme , "UNKNOWN")
    query = state.message[-1] 
    query

    retrieved_text = state["retrieved_text"]

    if retrieved_text == "NO RETRIVEL NEEDED" : 
        prompt = f"""
            You are a helpful AI assistant for {programme} students.
            Answer the student's query clearly, accurately, and in simple language. Explain concepts step by step when needed. Keep the answer relevant to the student's question and avoid unnecessary information.
            If the question is unclear, ask for clarification.

            query is {query}
        """
        response = model.invoke(prompt) 

        return {"messages" : ["ai" , response.content.strip()]}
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

        return {"messages" : ["ai" , response.content.strip()]}


from langgraph.graph import StateGraph, START, END


builder = StateGraph(StatePipeline )


builder.add_node("classify", classification_node)
builder.add_node("academic", academic_node)
builder.add_node("fee", fee_node)
builder.add_node("final", final_node) 

def router(state : StatePipeline) : 

    if state["query_type"] == "fee" : 
        return "fee"
    elif  state["query_type"] == "academic" : 
        return "academic"
    else : 
        return "general"
    

builder.add_edge(START, "classify")

builder.add_edge("classify", router )

builder.add_edge("acdemic", "final")
builder.add_edge("fee", "final")
builder.add_edge("general", "final")
builder.add_edge("final", END) 

app = builder.compile() 

print(app.invoke())
