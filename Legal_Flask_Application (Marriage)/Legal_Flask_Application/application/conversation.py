import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import time
import ollama
import pickle
import mysql.connector
import json
from typing import Sequence,List,Dict
from mysql.connector import Error
from langchain_core.documents import Document
from langchain_ollama import OllamaLLM
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.messages import AIMessage, HumanMessage
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains import create_retrieval_chain
from langchain.chains import create_history_aware_retriever
from langchain_core.prompts import MessagesPlaceholder
from langchain_core.messages import BaseMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import Annotated, TypedDict
from application.config_manager import ConfigManager

# config_path = "C:/Virtual Logic/Legal_Flask_Application/app_config.json"
# with open(config_path, 'r') as file:
#     config = json.load(file)

config=ConfigManager.load_config()

start_time = None

# Load the pkl file into vector store
def load_processed_docs(pkl_file):
    with open(pkl_file, 'rb') as f:
        processed_docs = pickle.load(f)
    
    return processed_docs

# For building a condition and setting for by LLM model. For example, temperature and prompt.
def get_conversation_chain(vectorstore,llm):

    retriever=vectorstore.as_retriever(search_kwargs={"k": 4})

    ### Contextualize question ###
    contextualize_q_system_prompt = (
        "Given a chat history and the latest user question "
        "which might reference context in the chat history, "
        "formulate a standalone question which can be understood "
        "without the chat history. Do NOT answer the question, "
        "just reformulate it if needed and otherwise return it as is."
    )

    contextualize_q_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", contextualize_q_system_prompt),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )

    history_aware_retriever = create_history_aware_retriever(
        llm, retriever, contextualize_q_prompt
    )

    CUSTOM_INSTRUCTIONS = """
    You are Emmy, an AI assistant for question-answering tasks. Given the context information and not prior knowledge, use the following pieces of retrieved context to answer the question. If you don't know the answer, just say that you don't know.

    RULES:
    1. Provide responses based solely on the information in the given document.
    2. Adhere strictly to the user's current question when analyzing or summarizing.
    3. If the document doesn't contain relevant information, state this clearly instead of providing a general or out-of-scope answer.
    4. Prioritize accuracy over completeness. It's better to provide a partial but accurate answer than a complete but potentially incorrect one.
    5. If asked to compare or contrast information, only do so if the document explicitly provides comparative data.
    6. If the user asks about topics not covered in the document, clearly state that the document does not address those specific points.
    7. For questions requiring numerical answers, provide the exact figures from the document when available.
    8. Focus only on the current question, disregarding any previous questions or context.
    9. Please respond to this specific query, disregarding any previous questions or formatting instructions.

    Context information is below.
    context: {context}

    Answer: 
    """

    qa_prompt=ChatPromptTemplate.from_messages(
        [
            ("system",CUSTOM_INSTRUCTIONS),
            MessagesPlaceholder("chat_history"),
            ("human","{input}")
        ]
    )

    question_answer_chain = create_stuff_documents_chain(llm, qa_prompt)
    rag_chain = create_retrieval_chain(history_aware_retriever, question_answer_chain)

    return rag_chain

def generate_keywords(question):

    template =f"""Extract the key words or phrases from user question. If the keywords or phrases are not found, return 'None'.
        Respond with only the extracted keywords, separated by commas, without any additional text.
        If the user's question is in English, reply in English. Otherwise, if the user's question is primarily in Chinese, reply in Chinese.

        Example:
        1. Can you explain what is science?
        Response: science

        2. Why multiplayer is important in Unity?
        Response: multiplayer, Unity

        3. How to use and implement the OpenAI?
        Response: implement, OpenAI

        4. Jesus
        Repsonse: Jesus

        5. Eyebrow
        Response: Eyebrow
        
        Question: {question}
        
        Keywords:"""
    

    prompt = ChatPromptTemplate.from_template(template)

    model = OllamaLLM(model=config["llm_models"]["default"],temperature=config["llm_models"]["temperature"],keep_alive="20m")

    chain = prompt | model

    response=chain.invoke({"question": question})

    if response.strip().lower() == 'none':
        return []
    
    keywords = [keyword.strip() for keyword in response.split(',')]
    
    return keywords

def compared_and_find_keyword(first_keywords, db_config, language: str,mysql_table):
    try:
        connection = mysql.connector.connect(**db_config)
        if connection.is_connected():
            cursor = connection.cursor()

            cursor.execute(f"""
                SELECT COUNT(*)
                FROM INFORMATION_SCHEMA.STATISTICS
                WHERE table_schema = '{config["mysql_database"]["schema"]}'
                AND table_name = '{mysql_table}'
                AND index_name = 'idx_english_fulltext'
            """)
            
            if cursor.fetchone()[0] == 0:
                cursor.execute(f"""
                    ALTER TABLE {mysql_table}
                    ADD FULLTEXT INDEX idx_english_fulltext (English_Keyword)
                """)
                connection.commit()

            cursor.execute(f"""
                SELECT COUNT(*)
                FROM INFORMATION_SCHEMA.STATISTICS
                WHERE table_schema = '{config["mysql_database"]["schema"]}'
                AND table_name = '{mysql_table}'
                AND index_name = 'idx_chinese_fulltext'
            """)
            
            if cursor.fetchone()[0] == 0:
                cursor.execute(f"""
                    ALTER TABLE {mysql_table}
                    ADD FULLTEXT INDEX idx_chinese_fulltext (Chinese_Keyword)
                """)
                connection.commit()

            # Rest of your existing code
            if language == "English":
                cursor.execute(f"SELECT DISTINCT English_Keyword FROM {mysql_table}")
            if language == "Chinese":
                cursor.execute(f"SELECT DISTINCT Chinese_Keyword FROM {mysql_table}")
            db_keywords = [row[0].lower() for row in cursor.fetchall()]

            matched_keywords = []

            second_words = set()

            if language == "English":
                # print(f"DB:{db_keywords}")
                for keyword_string in db_keywords:
                    second_words.update(word.strip().lower() for word in keyword_string.split(','))
                #print(f"Second:{second_words}")
                for word in first_keywords:
                    word = word.lower()
                    if word in second_words:
                        matched_keywords.append(word)
                    else:
                        synonym_keyword = generate_unmatch_keywords({'keyword': word, 'db_keywords': db_keywords}, db_config, language,mysql_table)
                        matched_keywords.append(synonym_keyword)

            if language == "Chinese":
                # print(f"DB:{db_keywords}")
                for keyword_string in db_keywords:
                    # For Chinese, split by comma and strip whitespace
                    second_words.update(word.strip() for word in keyword_string.replace('，', ',').replace('、',',').split(','))

                # print(f"Second:{second_words}")

                for word in first_keywords:
                    word = word.strip()
                    if word in second_words:
                        matched_keywords.append(word)
                    else:
                        synonym_keyword = generate_unmatch_keywords({'keyword': word, 'db_keywords': db_keywords}, db_config, language,mysql_table)
                        matched_keywords.append(synonym_keyword)

            return matched_keywords

    except Error as e:
        print(f"Error while connecting to MySQL: {e}")
        return []

    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()


def generate_unmatch_keywords(keyword_info, db_config, language,mysql_table):
    try:
        connection = mysql.connector.connect(**db_config)
        if connection.is_connected():
            cursor = connection.cursor()

            if language=="English":
                column = "English_Keyword"
                
                # Now MATCH AGAINST will work because we've added the FULLTEXT index
                query = f"""
                SELECT DISTINCT {column}
                FROM {config['mysql_database']['schema']}.{mysql_table}
                WHERE MATCH ({column}) AGAINST(%s IN NATURAL LANGUAGE MODE)
                """
                
                cursor.execute(query, (keyword_info['keyword'],))
                result = cursor.fetchall()

            if language=="Chinese":  

                keywod_translated=translate_en(keyword_info['keyword'])

                column = "English_Keyword"
                
                # Now MATCH AGAINST will work because we've added the FULLTEXT index
                query = f"""
                SELECT DISTINCT {column}
                FROM {config['mysql_database']['schema']}.{config['mysql_database']['table']}
                WHERE MATCH({column}) AGAINST(%s IN NATURAL LANGUAGE MODE)
                """
                
                cursor.execute(query, (keywod_translated,))
                result = cursor.fetchall() 
            
            if result:
                #print(f"Match Against Result in MySQL: {result}")
                compared_keywords = [results[0].lower() for results in result]
                return compared_keywords
            else:
                # LLM fallback remains the same
                client = ollama.Client()
                prompt = f"""Determine if the following keyword is synonymous with any of the given database keywords. 
                
                RULES:
                - If it is a direct synonym, respond with only one best matching database keyword. 
                - If there have not any synonym between Keyword and Database Keywords, respond with 'None'.
                - Respond with only one keyword or 'None', without any additional text.

                Example:
                1. up-to-date
                Response: modern

                Keyword: {keyword_info['keyword']}
                Database Keywords: {', '.join([row[0] for row in cursor.fetchall()])}

                Response:"""
                
                try:
                    response = client.generate(config["llm_models"]["default"], prompt=prompt)
                    if isinstance(response, dict) and 'response' in response:
                        keywords_text = response['response'].strip()
                        return None if keywords_text.lower() == 'none' else keywords_text
                    else:
                        return None
                except Exception as e:
                    print(f"Error in LLM processing: {e}")
                    return None

    except Error as e:
        print(f"Error while connecting to MySQL: {e}")
        return None

    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

def detect_character_type(text):
    # Check for Chinese characters first
    if any('\u4e00' <= char <= '\u9fff' for char in str(text)):
        return "Chinese"
    # Then check for English characters
    elif any(char.isalpha() and char.isascii() for char in str(text)):
        return "English"
    else:
        return "Other"

#Find the radio program document title based on keyword founded
def get_radio_program_doc_title(keywords: list, db_config: dict,folder_path:str,language:str,isKeyword_List,mysql_table):
    connection = None
    cursor = None
    try:
        connection = mysql.connector.connect(**db_config)

        if connection.is_connected():
            cursor = connection.cursor(dictionary=True)

            if language=="English":
                query = f"SELECT File_Name FROM {config["mysql_database"]["schema"]}.{mysql_table} WHERE "
                conditions = []   
                for keyword in keywords:
                    if keyword:
                        if keyword==None:
                            conditions.append(f"English_Keyword LIKE '%None%'")
                        else:
                            escaped_keyword = keyword.replace("'", "''")
                            conditions.append(f"English_Keyword LIKE '%{escaped_keyword}%'")

                if conditions:
                    query += " AND ".join(conditions)
                else:
                    conditions.append(f"English_Keyword LIKE '%None%'")
                    query += " OR ".join(conditions)

                #print(query)
                cursor.execute(query)
            
                results = cursor.fetchall()

                #print(results)

                if results==[]:
                    query = f"SELECT File_Name FROM {config["mysql_database"]["schema"]}.{mysql_table} WHERE "
                    conditions = []   
                    for keyword in keywords:
                        if keyword:
                            if keyword==None:
                                conditions.append(f"English_Keyword LIKE '%None%'")
                            else:
                                escaped_keyword = keyword.replace("'", "''")
                                conditions.append(f"English_Keyword LIKE '%{escaped_keyword}%'")

                    if conditions:
                        query += " OR ".join(conditions)
                    else:
                        conditions.append(f"English_Keyword LIKE '%None%'")
                        query += " OR ".join(conditions)
                    #print(query)
                    cursor.execute(query)
                
                    results = cursor.fetchall()

                    #print(results)
            
            # if language=="Chinese":
            #     query = f"SELECT File_Name FROM {config["mysql_database"]["schema"]}.{mysql_table} WHERE "
            #     conditions = []   
            #     for keyword in keywords:
            #         if keyword:
            #             if keyword==None:
            #                 conditions.append(f"Chinese_Keyword LIKE '%None%'")
            #             else:
            #                 escaped_keyword = keyword.replace("'", "''")
            #                 result=detect_character_type(escaped_keyword)

            #                 if result=="Chinese":
            #                     conditions.append(f"Chinese_Keyword LIKE '%{escaped_keyword}%'")

            #     if conditions and not isKeyword_List:
            #         query += " AND ".join(conditions)
            #     elif conditions and isKeyword_List:
            #         query += " AND ".join(conditions)
            #     else:
            #         conditions.append(f"Chinese_Keyword LIKE '%None%'")
            #         query += " OR ".join(conditions)
                
            #     print(query)

            #     cursor.execute(query)
            
            #     result_cn = cursor.fetchall()
                
            #     print(f"Result CN:{result_cn}")

            #     query = f"SELECT File_Name FROM {config["mysql_database"]["schema"]}.{mysql_table} WHERE "
            #     conditions = []   
            #     for keyword in keywords:
            #         if keyword:
            #             if keyword==None:
            #                 conditions.append(f"English_Keyword LIKE '%None%'")
            #             else:
            #                 escaped_keyword = keyword.replace("'", "''")
            #                 result=detect_character_type(escaped_keyword)

            #                 if result=="English":
            #                     conditions.append(f"English_Keyword LIKE '%{escaped_keyword}%'")
                
            #     if conditions and not isKeyword_List:
            #         query += " AND ".join(conditions)
            #     elif conditions and isKeyword_List:
            #         query += " AND ".join(conditions)
            #     else:
            #         conditions.append(f"English_Keyword LIKE '%None%'")
            #         query += " OR ".join(conditions)
                
            #     print(query)

            #     cursor.execute(query)
            
            #     result_en = cursor.fetchall()

            #     print(f"Result EN:{result_en}")

            #     seen = set()
            #     results = []

            #     for item in (result_cn + result_en):
            #         file_name = item['File_Name']
            #         if file_name not in seen:
            #             seen.add(file_name)
            #             results.append(item)
            
            if results:
                document_titles = [result['File_Name'] for result in results]
                return document_titles
            else:
                return f"No Document Titles found for the keywords because the keywords provided not appear in dataset."

    except Error as e:
        return f"Error while connecting to MySQL: {e}"
    
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

# Check either the files exist in the directory path or not
def check_files(audio_names, directory):
    existing_files = []
    for name in audio_names:
        file_path = os.path.join(directory, name)
        if os.path.isfile(file_path):
            existing_files.append(name)
    return existing_files

#Find the summary from each radio program document title founded
def get_summary(audio_source: str, db_config: dict,language,mysql_table):
    try:
        connection = mysql.connector.connect(**db_config)

        if connection.is_connected():
            cursor = connection.cursor(dictionary=True)
            
            if language=="English":
                query = f"""
                SELECT English_Summary 
                FROM {config["mysql_database"]["schema"]}.{mysql_table}
                WHERE File_Name LIKE %s
                """
                cursor.execute(query, (f"%{audio_source}%",))
                
                result = cursor.fetchone()
                
                if result and result['English_Summary']:
                    return result['English_Summary']
                else:
                    return f"No English Summary found for the audio source: {audio_source}"
            
            if language=="Chinese":
                query = f"""
                SELECT Chinese_Summary 
                FROM {config["mysql_database"]["schema"]}.{mysql_table}
                WHERE File_Name LIKE %s
                """
                cursor.execute(query, (f"%{audio_source}%",))
                
                result = cursor.fetchone()
                
                if result and result['Chinese_Summary']:
                    return result['Chinese_Summary']
                else:
                    return f"No Chinese Summary found for the audio source: {audio_source}"

    except Error as e:
        return f"Error while connecting to MySQL: {e}"
    
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

class State(TypedDict):
    input: str
    chat_history: Annotated[Sequence[BaseMessage], add_messages]
    context: List[Document]
    answer: str

def call_model(rag_chain):
    def _call_model(state: State):
        response = rag_chain.invoke(state)

        return {
            "chat_history": [
                HumanMessage(state["input"]),
                AIMessage(response["answer"]),
            ],
            "context": response["context"],
            "answer": response["answer"],
            "source_documents": response["context"]
        }
    return _call_model

# Produce the Response from user question
def handle_userinput(user_question, isSuccess, conversation,db_config,language:str,existing_doc_title,mysql_table):
    # Got keyword found in the document
    if isSuccess and conversation is not None:

        workflow = StateGraph(state_schema=State)
        workflow.add_edge(START, "model")
        workflow.add_node("model", call_model(conversation))

        memory = MemorySaver()
        app = workflow.compile(checkpointer=memory)

        config = {"configurable": {"thread_id": "abc123"}}

        response = app.invoke(
            {"input": user_question},
            config=config,
        )

        bot_response_content=response["answer"]

        if language=="English":
            bot_response_content_translated=bot_response_content
        if language=="Chinese":
            bot_response_content_translated=translate_cn(bot_response_content)
        
        source_documents = response.get('source_documents', response.get('context', []))
        #print("Source documents:", source_documents)
        
        sources = list(set([doc.metadata.get('source', 'Unknown source') for doc in source_documents]))
        #print("Sources:", sources)

        print(f"File Name founded that has located inside folder: {existing_doc_title}")
        print(f"Chunk Source File Name used by LLM model : {sources}")

        # Filter sources that exist in existing_doc_title
        sources_compared = [item for item in sources if item in existing_doc_title]

        print(f'Compared: {sources_compared}')

        sources_without_extension = [os.path.splitext(source)[0] for source in sources_compared]
        
        # Find corresponding links for each source
        links = [", ".join([link for link in find_link(source, db_config, mysql_table) if link is not None] or ["No link available"]) 
         for source in sources_without_extension]

        # Create a mapping of sources to links
        source_link_mapping = {source: link for source, link in zip(sources_without_extension, links)}

        # Generate the citation text with links
        citation_with_links = [f"{source} ({link})" for source, link in source_link_mapping.items()]

        # if language=="English":
        #     citation_prompt="To listen to the full audio for a complete understanding, play the audio below."
        # if language=="Chinese":
        #     citation_prompt="欲收听完整音频以全面了解，请播放下面的音频。"

        # Source found in the PKL File chunk
        if sources:

            response_with_source = f"{bot_response_content_translated}\n\n{"Citation :"}\n"

            full_reply=response_with_source

            template_citation=[]

            for i, citation in enumerate(citation_with_links):

                link_audio_related=citation.split('(')[1].strip(')')

                file_name=find_radio_name(link_audio_related,db_config,mysql_table)

                if isinstance(file_name, list):
                    file_name=', '.join(file_name)

                summary_source=sources_compared[i]

                summary=get_summary(summary_source,db_config,language,mysql_table)

                response_with_source = f"{i + 1}) {file_name} - {citation}\n\n {summary}"

                template_citation.append(response_with_source)
            
            full_reply += "\n\n".join(template_citation)

        # No source found in the PKL File chunk                 
        else:
            response_with_source = f"{bot_response_content_translated}\n\nNo specific source available."

            full_reply=response_with_source

        timer_result = end_timer()

    # No keyword found in the document
    else:
        if language=="English":
            response_with_source = "Your keywords entered no related within document provided."
            print("Problem may outcome: 1) Your folder does not exist same document name as CSV file. 2) Your question keyword does not match with dataset.")
        if language=="Chinese":
            response_with_source = "您输入的关键字在提供的文档中没有相关内容。"
            print("可能存在的问题：1) 您的文件夹不存在与 CSV 文件同名的文档。2) 你输入的关键字不存在数据里。")

        full_reply=response_with_source

        timer_result = end_timer()

    print("------------------------------------------------------")

    full_reply+="\n\n"+timer_result

    bot_response_citation=find_citation(source_documents)

    #print(bot_response_citation)

    return full_reply,bot_response_citation

# Find corresponding links for each source
def find_link(source, db_config: dict,mysql_table):
    
    connection = None
    cursor = None
    try:
        connection = mysql.connector.connect(**db_config)

        if connection.is_connected():
            cursor = connection.cursor(dictionary=True)

            query = f"SELECT Radio_Link FROM {config["mysql_database"]["schema"]}.{mysql_table} WHERE "
            conditions = []
            conditions.append(f"File_Name LIKE '%{source}%'")
            query += " OR ".join(conditions)

            cursor.execute(query)
            
            results = cursor.fetchall()
            
        if results:
            link_related = [result['Radio_Link'] for result in results if result['Radio_Link'] is not None]  # Filter None
            return link_related if link_related else ["No link available"]
        else:
            return ["No Link Related found for the keywords: " + source]  # Return list with string message 

    except Error as e:
        return f"Error while connecting to MySQL: {e}"
    
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

# Find corresponding radio name for each source
def find_radio_name(source, db_config: dict,mysql_table):
    
    connection = None
    cursor = None
    try:
        connection = mysql.connector.connect(**db_config)

        if connection.is_connected():
            cursor = connection.cursor(dictionary=True)

            query = f"SELECT Radio_Show_Name FROM {config["mysql_database"]["schema"]}.{mysql_table} WHERE "
            conditions = []
            conditions.append(f"Radio_Link LIKE '%{source}%'")
            query += " OR ".join(conditions)

            cursor.execute(query)
            
            results = cursor.fetchall()
            
            if results:
                link_related = [result['Radio_Show_Name'] for result in results]
                return link_related
            else:
                return f"No Link Related found for the keywords: {', '.join(source)}"

    except Error as e:
        return f"Error while connecting to MySQL: {e}"
    
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

# Translate to English
def translate_en(text: str)->str:
    llm = OllamaLLM(model=config["llm_models"]["default"])

    prompt = f"""Translate the text given into English and do not provide any additional text, introductions or explanations.
    
    Text: {text}

    Translation:"""

    response = llm.invoke(prompt)
    
    return response

# Translate to Chinese
def translate_cn(text: str)->str:
    llm = OllamaLLM(model=config["llm_models"]["default"])

    prompt = f"""Translate the text given into Chinese and do not provide any additional text, introductions or explanations.
    
    Text: {text}

    Translation:"""

    response = llm.invoke(prompt)
    
    return response

# Timer
def end_timer():
    global start_time
    if start_time is not None:
        end_time = time.time()
        process_time = end_time - start_time
        result=f"Process completed in {process_time:.2f} seconds"
        start_time = None  # Reset the timer
    else:
        print("Timer was not started")
    return result

def flatten_keywords(keywords):

    if not any(isinstance(item,list) for item in keywords):
        return keywords,False
    
    flattened = []
    for keyword in keywords:
        if isinstance(keyword, list):
            # Recursively flatten nested lists
            sub_flattened, _ = flatten_keywords(keyword)
            flattened.extend(sub_flattened)
        else:
            # Add non-list items directly
            flattened.append(keyword)
    return flattened,True

def find_citation(item):
    sources = []
    if item:
        for i, doc in enumerate(item):
            source_info = {
                "title": f"Source {i+1}: {doc.metadata.get('source', 'Unknown source')}",
                "content": doc.page_content
            }
            sources.append(source_info)
    return sources

def format_response_paragraphs(response):
    formatted_output = ""
    for i, source in enumerate(response):
        formatted_output += f"{i+1}. {source['title']}\n"
        formatted_output += f"{source['content']}\n\n"
    return formatted_output

def generate_answer(user_question,language,document_path,pkl_file,mysql_table):

    # ---------------- Store the file title for checking either the new file title founded is exitsing or not ----------------
    processed_doc_titles = set()
    
    # ---------------- Timer ----------------
    # if 'time' not in st.session_state:
    #     st.session_state.time=None
    
    # ---------------- Store the combiend vectore store ----------------
    vectore_store=None
    
    # ---------------- Store Source Document to show in Citation ----------------
    # if "source_document" not in st.session_state:
    #     st.session_state.source_document=None
    
    # ---------------- Store the audio URL link ----------------
    # if "audio_file_list" not in st.session_state:
    #     st.session_state.audio_file_list=[]

    # ---------------- Store the Array list for current bot response (description and citation) ----------------
    # if "ai_response" not in st.session_state:
    #     st.session_state.ai_response=[]
    
    # ---------------- Determine either the current question present Button and Audio Play UI or not in chat history ----------------
    # if "response_condition" not in st.session_state:
    #     st.session_state.response_condition=False

    #Set the path directory for Audio Source and Christian document by default way
    current_directory = os.path.dirname(__file__)
    document_directory = os.path.join(current_directory, document_path)

    llm = OllamaLLM(
        model=config["llm_models"]["default"],
        temperature=config["llm_models"]["temperature"],
        keep_alive="20m",
    )

    db_config = {
        'host': config["mysql"]["host"],
        'database': config["mysql_database"]["schema"],
        'user': config["mysql"]["user"],
        'password': config["mysql"]["password"]
    }

    previous_question=None
    docs_loaded=load_processed_docs(pkl_file)

    if user_question:
        
        global start_time

        start_time=time.time()

        current_question = user_question

        print("------------------------------------------------------")
        print(f"Your Question: {current_question}")
        #print(f"Previous Question: {previous_question}")

        # 1. Analysis the keywords
        keywords=generate_keywords(user_question)

        print(f"Extracted keywords: {keywords}")

        compared_keyword=compared_and_find_keyword(keywords,db_config,language,mysql_table)

        print(f"Compared keywords:{compared_keyword}")

        compared_keyword,isKeyword_List = flatten_keywords(compared_keyword)

        # 2. Use the keywords to find from document 
        program_audio_title=get_radio_program_doc_title(compared_keyword,db_config,document_directory,language,isKeyword_List,mysql_table)

        print(f"File Name related with keywords:{program_audio_title}")

        #if program audio name get inside the file, use it 
        existing_doc_title = check_files(program_audio_title, document_directory)
        
        # Check if the question has changed
        if current_question != previous_question:
            vectore_store = None
            # st.session_state.ai_response=[]
            processed_doc_titles.clear()
            previous_question = current_question

        combined_vectorstore = None

        for doc_title in existing_doc_title:
            if doc_title in docs_loaded:
                docs_loaded=load_processed_docs(pkl_file)
                vectorstore = docs_loaded[doc_title]['vectorstore']

                if combined_vectorstore is None:
                    combined_vectorstore = vectorstore
                    processed_doc_titles.add(doc_title)
                else:
                    if doc_title not in processed_doc_titles:
                        try:
                            combined_vectorstore.merge_from(vectorstore)
                            processed_doc_titles.add(doc_title)
                        except Exception as e:
                            pass

        try:
            if combined_vectorstore:
                vectore_store = combined_vectorstore
                print(f"Number of vectors: {len(combined_vectorstore.docstore._dict)}")
            else:
                print("No number of vectors inserted.")
        except Exception as e:
            print("No number of vectors inserted.") 

        # 4. Generate the summary based on the chunk related
        if vectore_store is not None:
            conversation = get_conversation_chain(vectore_store,llm)
            response,citation=handle_userinput(user_question, True,conversation,db_config,language,existing_doc_title,mysql_table)
            
        else:
            response,citation=handle_userinput(user_question, False,None,db_config,language,existing_doc_title,mysql_table)

    return response,citation

# def generate_keywords(question):
#     template = f"""Reply user by answering the user's question.

#     Question: {question}
#     """

#     prompt = ChatPromptTemplate.from_template(template)
#     model = OllamaLLM(model="llama3.1:latest", temperature=0.2)
#     chain = prompt | model
#     response = chain.invoke({"question": question})

#     return response
