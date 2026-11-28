import streamlit as st
import requests
import os

from bs4 import BeautifulSoup
from groq import Groq
from ddgs import DDGS
from dotenv import load_dotenv


# ----------------------------------
# 1. PAGE CONFIGURATION
# ----------------------------------

st.set_page_config(
    page_title="Smart Campus FAQ Assistant",
    page_icon="🎓",
    layout="wide"
)

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


# ----------------------------------
# 2. UNIVERSITY INFORMATION
# ----------------------------------

UNIVERSITY = "Manav Rachna International Institute of Research and Studies (MRIIRS)"

OFFICIAL_PAGES = [
    "https://manavrachna.edu.in/mriirs",
    "https://manavrachna.edu.in/mriirs/admissions/admission-process",
    "https://manavrachna.edu.in/mriirs/academics/academic",
    "https://manavrachna.edu.in/mriirs/admissions/student-falicitation-centre",
    "https://manavrachna.edu.in/mriirs/life/infrastructure-and-support-services",
    "https://manavrachna.edu.in/mriirs/academics/examinations"
]


# ----------------------------------
# 3. WEBPAGE DATA EXTRACTION
# ----------------------------------

def extract_website_data(url):

    try:

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        response = requests.get(
            url,
            headers=headers,
            timeout=12
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        for tag in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header"
        ]):
            tag.decompose()

        title = soup.title.string if soup.title else url

        content = soup.get_text(
            separator=" ",
            strip=True
        )

        return {
            "title": title,
            "url": url,
            "content": content[:7000]
        }

    except Exception:
        return None


# ----------------------------------
# 4. INTERNET SEARCH
# ----------------------------------

def search_university(query):

    results = []

    try:

        search_query = (
            f"site:manavrachna.edu.in/mriirs {query}"
        )

        with DDGS() as search:

            search_results = search.text(
                search_query,
                max_results=5
            )

            for item in search_results:

                url = item.get("href", "")

                if (
                    "manavrachna.edu.in/mriirs" in url
                    and url.startswith("https://")
                ):

                    results.append(url)

    except Exception as e:

        st.warning(
            "Internet search is temporarily unavailable. "
            "Using the official university webpages instead."
        )

    # Add official university pages as fallback

    for url in OFFICIAL_PAGES:

        if url not in results:
            results.append(url)

    return results[:8]


# ----------------------------------
# 5. FETCH RELEVANT INFORMATION
# ----------------------------------

def get_university_information(query):

    urls = search_university(query)

    documents = []
    sources = []

    for url in urls:

        data = extract_website_data(url)

        if data and data["content"]:

            documents.append(
                f"""
                PAGE TITLE: {data['title']}

                SOURCE: {data['url']}

                INFORMATION:
                {data['content']}
                """
            )

            sources.append({
                "title": data["title"],
                "url": data["url"]
            })

    context = "\n\n".join(documents)

    return context[:25000], sources


# ----------------------------------
# 6. AI API CONNECTION
# ----------------------------------

def generate_response(question, context, history):

    if not API_KEY:
        return "API key not found. Please check your .env file."

    client = Groq(api_key=API_KEY)

    system_prompt = f"""

    You are Smart Campus Assistant, an intelligent
    university information chatbot for {UNIVERSITY}.

    Your purpose is to help students, applicants
    and visitors with university-related questions.

    Use the following information retrieved from
    university webpages:

    {context}

    INSTRUCTIONS:

    1. Answer in simple and understandable language.
    2. Give clear and helpful responses.
    3. Use the retrieved university information.
    4. Never invent university fees, dates, rules
       or official announcements.
    5. If information is unavailable, clearly say so.
    6. For updated information, recommend checking
       the official MRIIRS website.
    7. Maintain a friendly and professional tone.
    8. You can answer follow-up questions using
       the conversation history.
    9. Stay focused on university-related assistance.

    """

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    # Add recent conversation history

    messages.extend(history[-8:])

    messages.append({
        "role": "user",
        "content": question
    })

    try:

        completion = client.chat.completions.create(

            model=MODEL,

            messages=messages,

            temperature=0.3,

            max_completion_tokens=1200

        )

        return completion.choices[0].message.content

    except Exception as e:

        return f"API Error: {str(e)}"


# ----------------------------------
# 7. CUSTOM DESIGN
# ----------------------------------

st.markdown("""
<style>

.stApp {
    background-color: #f4f7fb;
}

.main-title {
    text-align: center;
    color: #163a70;
    font-size: 36px;
    font-weight: bold;
}

.subtitle {
    text-align: center;
    color: #52647a;
    font-size: 17px;
}

.stChatMessage {
    border-radius: 12px;
}

</style>
""", unsafe_allow_html=True)


# ----------------------------------
# 8. SIDEBAR
# ----------------------------------

with st.sidebar:

    st.title("🎓 Smart Campus")

    st.write("University Information Assistant")

    st.divider()

    st.subheader("About")

    st.write(
        "This AI chatbot helps students find "
        "information about MRIIRS."
    )

    st.divider()

    st.subheader("Quick Questions")

    quick_questions = [
        "Tell me about MRIIRS",
        "What is the admission process?",
        "What facilities are available?",
        "Tell me about examinations",
        "Where is the campus located?",
        "How can I contact the university?"
    ]

    for question in quick_questions:

        if st.button(question, use_container_width=True):

            st.session_state.pending_question = question

    st.divider()

    if st.button("🗑️ Clear Chat"):

        st.session_state.messages = []
        st.rerun()

    if st.button("🔄 Refresh University Data"):

        extract_website_data.clear()
        st.success("Website cache cleared. New data will be fetched.")


# ----------------------------------
# 9. MAIN DASHBOARD
# ----------------------------------

st.markdown(
    '<div class="main-title">🎓 Smart Campus FAQ Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Your AI-powered University Information Assistant'
    '</div>',
    unsafe_allow_html=True
)

st.write("")

st.info(
    "Ask anything about Manav Rachna International "
    "Institute of Research and Studies (MRIIRS)."
)


# ----------------------------------
# 10. CHAT HISTORY
# ----------------------------------

if "messages" not in st.session_state:

    st.session_state.messages = []


if "pending_question" not in st.session_state:

    st.session_state.pending_question = None


# Display previous messages

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# ----------------------------------
# 11. USER INPUT
# ----------------------------------

question = st.chat_input(
    "Ask your university-related question..."
)

if st.session_state.pending_question:

    question = st.session_state.pending_question

    st.session_state.pending_question = None


# ----------------------------------
# 12. PROCESS QUESTION
# ----------------------------------

if question:

    st.session_state.messages.append({

        "role": "user",
        "content": question

    })

    with st.chat_message("user"):

        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner(
            "Searching university information..."
        ):

            context, sources = get_university_information(
                question
            )

            answer = generate_response(
                question,
                context,
                st.session_state.messages[:-1]
            )

            st.markdown(answer)

            if sources:

                with st.expander(
                    "📚 View Information Sources"
                ):

                    for source in sources:

                        st.markdown(
                            f"- [{source['title']}]({source['url']})"
                        )

            else:

                st.warning(
                    "No university webpages could be retrieved."
                )

    st.session_state.messages.append({

        "role": "assistant",
        "content": answer

    })