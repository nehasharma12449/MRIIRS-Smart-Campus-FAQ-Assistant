import streamlit as st
import requests
import os

from bs4 import BeautifulSoup
from groq import Groq
from ddgs import DDGS
from dotenv import load_dotenv


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="MRIIRS Smart Campus Assistant",
    page_icon="🎓",
    layout="wide"
)

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

UNIVERSITY = (
    "Manav Rachna International Institute "
    "of Research and Studies (MRIIRS)"
)


# ==========================================
# 2. OFFICIAL UNIVERSITY PAGES
# ==========================================

OFFICIAL_PAGES = [
    "https://manavrachna.edu.in/mriirs",

    "https://manavrachna.edu.in/mriirs/admissions/admission-process",

    "https://manavrachna.edu.in/mriirs/academics/academic",

    "https://manavrachna.edu.in/mriirs/admissions/student-falicitation-centre",

    "https://manavrachna.edu.in/mriirs/life/infrastructure-and-support-services",

    "https://manavrachna.edu.in/mriirs/academics/examinations"
]


# ==========================================
# 3. BUILT-IN UNIVERSITY INFORMATION
# ==========================================

BUILT_IN_INFORMATION = """
UNIVERSITY NAME:
Manav Rachna International Institute of Research
and Studies (MRIIRS).

LOCATION:
Plot A, Sector 43, Aravalli Hills,
Delhi-Surajkund Road, Faridabad,
Haryana - 121004, India.

GENERAL CONTACT:
MRIIRS Phone: +91-129-4198000

General Enquiry Email:
admissions@manavrachna.edu.in

ACADEMIC FACILITIES:
MRIIRS provides academic infrastructure,
laboratories, ICT-enabled classrooms,
digital learning facilities and campus Wi-Fi.

STUDENT SERVICES:
The university provides student support services
through its Students Facilitation Centre.
These services cover academic queries,
financial requests, examination assistance,
housing, transportation and general services.

EXAMINATION SYSTEM:
The university follows a semester-based system
with internal assessments and end-semester
examinations. Internal assessment may include
assignments, quizzes, presentations and projects.

OFFICIAL WEBSITE:
https://manavrachna.edu.in/mriirs

IMPORTANT:
This is basic reference information.
For current courses, fees, admission dates,
eligibility and notifications, consult the
latest official MRIIRS webpages.
"""


# ==========================================
# 4. EXTRACT WEBSITE INFORMATION
# ==========================================

@st.cache_data(ttl=3600, show_spinner=False)
def extract_website_data(url):

    try:

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
            )
        }

        response = requests.get(
            url,
            headers=headers,
            timeout=15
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
            "header",
            "noscript"
        ]):

            tag.decompose()

        title = (
            soup.title.get_text(strip=True)
            if soup.title
            else url
        )

        content = soup.get_text(
            separator=" ",
            strip=True
        )

        if len(content) < 100:
            return None

        return {
            "title": title,
            "url": url,
            "content": content[:8000]
        }

    except requests.RequestException as e:

        return {
            "title": "Website retrieval error",
            "url": url,
            "content": "",
            "error": str(e)
        }

    except Exception as e:

        return {
            "title": "Extraction error",
            "url": url,
            "content": "",
            "error": str(e)
        }


# ==========================================
# 5. SEARCH OFFICIAL UNIVERSITY WEBSITE
# ==========================================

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
                    url.startswith("https://")
                    and "manavrachna.edu.in/mriirs" in url
                    and url not in results
                ):

                    results.append(url)

    except Exception as e:

        st.warning(
            f"Online search could not be completed: {e}"
        )

    # Always include official fallback pages

    for url in OFFICIAL_PAGES:

        if url not in results:
            results.append(url)

    return results[:8]


# ==========================================
# 6. GET UNIVERSITY INFORMATION
# ==========================================

def get_university_information(query):

    urls = search_university(query)

    documents = []

    sources = []

    errors = []

    for url in urls:

        data = extract_website_data(url)

        if data:

            if data["content"]:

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

            elif data.get("error"):

                errors.append(
                    f"{url}: {data['error']}"
                )

    # Add built-in information as a backup

    context = (
        "BUILT-IN UNIVERSITY REFERENCE:\n"
        + BUILT_IN_INFORMATION
        + "\n\n"
        + "\n\n".join(documents)
    )

    # Include homepage as a basic reference

    if not any(
        source["url"] == OFFICIAL_PAGES[0]
        for source in sources
    ):

        sources.append({
            "title": "MRIIRS Official Website",
            "url": OFFICIAL_PAGES[0]
        })

    return context[:30000], sources, errors


# ==========================================
# 7. GENERATE AI RESPONSE
# ==========================================

def generate_response(question, context, history):

    if not API_KEY:

        return (
            "Groq API key was not found. "
            "Please check your .env file."
        )

    try:

        client = Groq(
            api_key=API_KEY
        )

        system_prompt = f"""

        You are Smart Campus FAQ Assistant.

        You help students, applicants and visitors
        with information about:

        {UNIVERSITY}

        UNIVERSITY INFORMATION:

        {context}

        YOUR INSTRUCTIONS:

        1. Answer in simple and understandable language.

        2. Give direct answers to the user's questions.

        3. Use the provided university information.

        4. Do not repeatedly give generic responses.

        5. Do not invent university fees, admission dates,
           course details or official announcements.

        6. If the answer is not available in the information,
           clearly explain that it could not be verified.

        7. Recommend the official MRIIRS website for
           information that may have changed.

        8. Answer follow-up questions using conversation
           history when relevant.

        9. Stay focused on MRIIRS and university-related
           assistance.

        10. Keep answers organized and student-friendly.

        """

        messages = [

            {
                "role": "system",
                "content": system_prompt
            }

        ]

        # Include recent conversation history

        messages.extend(
            history[-8:]
        )

        messages.append({

            "role": "user",
            "content": question

        })

        completion = client.chat.completions.create(

            model=MODEL,

            messages=messages,

            temperature=0.3,

            max_completion_tokens=1200

        )

        answer = completion.choices[0].message.content

        if not answer:

            return (
                "The AI did not return an answer. "
                "Please try asking your question again."
            )

        return answer

    except Exception as e:

        return (
            "Unable to generate an AI response.\n\n"
            f"Error details: {str(e)}"
        )


# ==========================================
# 8. CUSTOM DASHBOARD DESIGN
# ==========================================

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

[data-testid="stSidebar"] {

    background-color: #eaf0fa;

}

[data-testid="stSidebar"] .stButton button {

    background-color: white !important;

    color: #163a70 !important;

    border: 1px solid #cbd7e8 !important;

    border-radius: 9px;

    font-weight: 600;

}

[data-testid="stSidebar"] .stButton button p {

    color: #163a70 !important;

}

[data-testid="stSidebar"] .stButton button:hover {

    background-color: #dce8f8 !important;

    border-color: #163a70 !important;

}

</style>

""", unsafe_allow_html=True)


# ==========================================
# 9. SESSION STATE
# ==========================================

if "messages" not in st.session_state:

    st.session_state.messages = []

if "pending_question" not in st.session_state:

    st.session_state.pending_question = None


# ==========================================
# 10. SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🎓 Smart Campus")

    st.write(
        "University Information Assistant"
    )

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

        "What courses are available?",

        "What is the admission process?",

        "What facilities are available?",

        "Tell me about examinations",

        "Where is the campus located?",

        "How can I contact the university?"

    ]

    for question in quick_questions:

        if st.button(
            question,
            use_container_width=True
        ):

            st.session_state.pending_question = question

            st.rerun()

    st.divider()

    if st.button(
        "🗑️ Clear Chat",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.session_state.pending_question = None

        st.rerun()

    if st.button(
        "🔄 Refresh University Data",
        use_container_width=True
    ):

        extract_website_data.clear()

        st.success(
            "University webpage cache cleared. "
            "New information will be fetched."
        )


# ==========================================
# 11. MAIN DASHBOARD
# ==========================================

st.markdown(

    '<div class="main-title">'
    '🎓 Smart Campus FAQ Assistant'
    '</div>',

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

    "Ask questions about Manav Rachna International "
    "Institute of Research and Studies (MRIIRS)."

)


# ==========================================
# 12. DISPLAY CHAT HISTORY
# ==========================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(
            message["content"]
        )


# ==========================================
# 13. USER INPUT
# ==========================================

question = st.chat_input(

    "Ask your university-related question..."

)

if st.session_state.pending_question:

    question = st.session_state.pending_question

    st.session_state.pending_question = None


# ==========================================
# 14. PROCESS USER QUESTION
# ==========================================

if question:

    st.session_state.messages.append({

        "role": "user",

        "content": question

    })

    with st.chat_message("user"):

        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner(
            "Searching MRIIRS university information..."
        ):

            context, sources, errors = (
                get_university_information(question)
            )

            answer = generate_response(

                question,

                context,

                st.session_state.messages[:-1]

            )

            st.markdown(answer)

            # Display sources

            if sources:

                with st.expander(
                    "📚 View Information Sources"
                ):

                    for source in sources:

                        st.markdown(
                            f"- [{source['title']}]"
                            f"({source['url']})"
                        )

            # Display retrieval problems

            if errors:

                with st.expander(
                    "⚠️ Website Retrieval Details"
                ):

                    for error in errors:

                        st.write(error)

            st.caption(
                "Please verify changing admission, fee "
                "and examination details through official "
                "MRIIRS announcements."
            )

    st.session_state.messages.append({

        "role": "assistant",

        "content": answer

    })