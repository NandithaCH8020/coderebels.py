import streamlit as st
import random
import copy
import uuid
import os
from html import escape
from datetime import date, timedelta
import pandas as pd

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="NEXTQ-AI | Adaptive Learning",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

TOPICS = ["Basic Mathematics", "Algebra", "Exponents"]

PAGES = [
    "Home Dashboard",
    "Student Assessment",
    "Results",
    "Learning DNA",
    "Learning Digital Twin",
    "AI Learning Path",
    "Performance Prediction",
    "Smart Revision",
    "AI Virtual Teacher",
    "Achievement Certificate"
]

TOTAL_QUESTIONS = 5

# =====================================================
# 2. SESSION STATE
# =====================================================

DEFAULTS = {
    "logged_in": False,
    "student_name": "",
    "email": "",
    "page": "Home Dashboard",
    "page_history": [],
    "answers": [],
    "mastery": {topic: 0.20 for topic in TOPICS},
    "difficulty": {topic: 2 for topic in TOPICS},
    "current_question": None,
    "feedback": None,
    "twin_mastery": None,
    "twin_sessions": 0,
    "revision_schedule": {},
    "assessment_started": False,
    "ai_chat_history": [],
    "teacher_history": []
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = copy.deepcopy(value)


# =====================================================
# 3. GEMINI AI HELPER — UPDATED CONNECTION
# =====================================================

def get_gemini_api_key():
    """Read Gemini API key safely from Streamlit Secrets or environment."""

    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""

    return (
        key
        or os.getenv("GEMINI_API_KEY", "")
        or os.getenv("GOOGLE_API_KEY", "")
    )


def get_gemini_model():
    """Read the configured Gemini model safely."""

    try:
        return st.secrets.get(
            "GEMINI_MODEL",
            "gemini-2.5-flash"
        )
    except Exception:
        return os.getenv(
            "GEMINI_MODEL",
            "gemini-2.5-flash"
        )


def get_ai_tutor_reply(chat_history):
    """
    Shared Gemini function used by:
    1. AI Virtual Teacher
    2. Floating NEXTQ AI Assistant
    """

    api_key = get_gemini_api_key()

    if not api_key:
        raise ValueError(
            "Gemini API key is missing. "
            "Add GEMINI_API_KEY in your Streamlit Cloud Secrets."
        )

    try:
        from google import genai
        from google.genai import types

    except ImportError as exc:
        raise ImportError(
            "Gemini package is missing. "
            "Add google-genai to your requirements.txt file."
        ) from exc

    client = genai.Client(api_key=api_key)

    topic_summary = ", ".join(
        f"{topic}: {st.session_state.mastery[topic] * 100:.0f}% mastery"
        for topic in TOPICS
    )

    system_instructions = f"""
You are NEXTQ-AI, a friendly, intelligent and patient AI teacher.

Student name:
{st.session_state.get("student_name", "Student")}

Student learning mastery:
{topic_summary}

Your responsibilities:

1. Answer academic and general questions.
2. Explain mathematics step by step.
3. Teach Python, Java, C++, SQL and programming.
4. Explain Artificial Intelligence and Machine Learning.
5. Teach DBMS, Operating Systems and Computer Networks.
6. Explain science, engineering and technology concepts.
7. Give simple examples for difficult concepts.
8. Help students prepare for examinations.
9. Explain code line by line when requested.
10. Adapt explanations to beginner-level understanding.
11. Help with English, writing and general knowledge.
12. Be friendly, supportive and accurate.

Use clear headings and examples where useful.
Give simple explanations suitable for college students.
Never invent facts.
Never claim to access live internet information.
"""

    contents = []

    for item in chat_history[-12:]:

        role = (
            "model"
            if item.get("role") == "assistant"
            else "user"
        )

        message = str(
            item.get("content", "")
        ).strip()

        if message:
            contents.append({
                "role": role,
                "parts": [{"text": message}]
            })

    if not contents:
        raise ValueError("Please enter a question.")

    response = client.models.generate_content(
        model=get_gemini_model(),
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_instructions,
            max_output_tokens=1500,
            temperature=0.7
        )
    )

    answer = getattr(response, "text", None)

    if not answer:
        raise RuntimeError(
            "Gemini returned an empty response. Please try again."
        )

    return answer.strip()


# =====================================================
# 4. NAVIGATION FUNCTIONS
# =====================================================

def navigate(page):
    if page in PAGES and page != st.session_state.page:
        st.session_state.page_history.append(
            st.session_state.page
        )
        st.session_state.page = page


def go_back():
    if st.session_state.page_history:
        st.session_state.page = st.session_state.page_history.pop()
    else:
        st.session_state.page = "Home Dashboard"


def restart_assessment():
    st.session_state.answers = []
    st.session_state.mastery = {
        topic: 0.20 for topic in TOPICS
    }
    st.session_state.difficulty = {
        topic: 2 for topic in TOPICS
    }
    st.session_state.current_question = None
    st.session_state.feedback = None
    st.session_state.twin_mastery = None
    st.session_state.twin_sessions = 0
    st.session_state.revision_schedule = {}
    st.session_state.assessment_started = True
    st.session_state.page_history = []
    st.session_state.page = "Student Assessment"


def logout():
    for key in list(st.session_state.keys()):
        del st.session_state[key]

    st.rerun()


def page_navigation(current_page, position="bottom"):
    if current_page not in PAGES:
        current_page = "Home Dashboard"

    current_index = PAGES.index(current_page)

    st.divider()
    st.markdown("### 🧭 Page Navigation")

    previous_col, home_col, next_col = st.columns(3)

    with previous_col:
        if current_index > 0:
            if st.button(
                "⬅️ Previous Page",
                key=f"{position}_previous_{current_page}",
                use_container_width=True
            ):
                navigate(PAGES[current_index - 1])
                st.rerun()
        else:
            st.button(
                "⬅️ Previous Page",
                key=f"{position}_previous_disabled",
                disabled=True,
                use_container_width=True
            )

    with home_col:
        if st.button(
            "🏠 Return to Dashboard",
            key=f"{position}_dashboard_{current_page}",
            use_container_width=True
        ):
            navigate("Home Dashboard")
            st.rerun()

    with next_col:
        if current_index < len(PAGES) - 1:
            next_page = PAGES[current_index + 1]

            if st.button(
                "Next Page ➡️",
                key=f"{position}_next_{current_page}",
                use_container_width=True
            ):
                navigate(next_page)
                st.rerun()
        else:
            if st.button(
                "🏠 Return Home",
                key=f"{position}_return_home",
                use_container_width=True
            ):
                navigate("Home Dashboard")
                st.rerun()


# =====================================================
# 5. CSS DESIGN AND ORIGINAL ANIMATIONS
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.block-container {
    max-width: 100% !important;
    width: 100% !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    width: 100%;
}

[data-testid="stSidebar"] [data-testid="stButton"] {
    width: 100%;
}

[data-testid="stSidebar"] [data-testid="stButton"] > button {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: flex-start;
    text-align: left;
    box-sizing: border-box;
}

.stApp {
    background:
        radial-gradient(circle at 15% 20%, #172c53 0%, transparent 35%),
        radial-gradient(circle at 85% 75%, #25184c 0%, transparent 35%),
        linear-gradient(135deg, #071426, #0c1730, #130f2d);
    color: #f5f7ff;
}

section.main {
    position: relative;
    z-index: 2;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0b1730, #10152c);
    border-right: 1px solid rgba(120, 180, 255, 0.15);
}

[data-testid="stPopover"] {
    position: fixed !important;
    right: 24px !important;
    bottom: 22px !important;
    z-index: 99999 !important;
    width: auto !important;
}

[data-testid="stPopover"] > button {
    border-radius: 999px !important;
    min-height: 54px !important;
    padding: 0.75rem 1.15rem !important;
    background: linear-gradient(110deg, #087fbd, #7046d6) !important;
    border: 1px solid rgba(125, 230, 255, 0.8) !important;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.45),
                0 0 22px rgba(50, 180, 255, 0.28) !important;
}

[data-testid="stPopoverBody"] {
    width: min(390px, calc(100vw - 36px)) !important;
    max-height: 70vh !important;
    overflow-y: auto !important;
    background: #101c36 !important;
    border: 1px solid rgba(110, 190, 255, 0.35) !important;
}

h1, h2, h3 {
    color: #f5f8ff !important;
}

p, label, span {
    color: #dce6ff;
}

.stButton > button {
    width: 100%;
    border: 1px solid rgba(90, 220, 255, 0.45);
    border-radius: 12px;
    padding: 0.7rem 1rem;
    color: white;
    font-weight: 700;
    background: linear-gradient(100deg, #1265a8, #6545c5);
    transition: 0.25s ease;
}

.stButton > button:hover {
    border-color: #70eaff;
    transform: translateY(-2px);
    box-shadow: 0 0 22px rgba(40, 190, 255, 0.35);
    color: white;
}

.stTextInput input {
    background: rgba(13, 28, 55, 0.9);
    color: white;
    border: 1px solid rgba(120, 190, 255, 0.35);
    border-radius: 10px;
}

[data-testid="stRadio"] label {
    background: rgba(25, 45, 80, 0.72);
    border: 1px solid rgba(100, 180, 255, 0.2);
    border-radius: 10px;
    padding: 8px 12px;
    margin: 5px 0;
}

[data-testid="stMetric"] {
    background: rgba(20, 40, 75, 0.75);
    border: 1px solid rgba(100, 180, 255, 0.25);
    border-radius: 14px;
    padding: 16px;
}

.nq-card {
    background: rgba(17, 35, 67, 0.82);
    border: 1px solid rgba(110, 190, 255, 0.23);
    border-radius: 18px;
    padding: 22px;
    margin: 12px 0;
    box-shadow: 0 12px 35px rgba(0,0,0,0.18);
    backdrop-filter: blur(12px);
}

.nq-highlight {
    color: #6ee7ff;
    font-weight: 800;
}

.login-card {
    max-width: 600px;
    margin: 45px auto;
    padding: 35px;
    background: rgba(15, 32, 62, 0.82);
    border: 1px solid rgba(100, 210, 255, 0.3);
    border-radius: 24px;
    box-shadow: 0 20px 70px rgba(0,0,0,0.3);
}

.small-note {
    color: #aabbdc;
    font-size: 13px;
}

/* Original animated scene */

.nq-scene {
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    overflow: hidden;
    pointer-events: none;
    z-index: 0;
}

.jelly-cube {
    position: absolute;
    width: 85px;
    height: 85px;
    border-radius: 24px;
    background: linear-gradient(
        135deg,
        rgba(0, 235, 255, 0.35),
        rgba(110, 70, 255, 0.25)
    );
    border: 1px solid rgba(130, 230, 255, 0.7);
    box-shadow: 0 0 30px rgba(0, 210, 255, 0.35),
                inset 0 0 25px rgba(255,255,255,0.16);
    backdrop-filter: blur(5px);
    animation: jellyMove 10s ease-in-out infinite;
}

.jelly1 { top: 10%; left: 8%; animation-delay: 0s; }
.jelly2 { top: 65%; left: 82%; animation-delay: -2s; }
.jelly3 { top: 28%; left: 73%; animation-delay: -4s; }
.jelly4 { top: 78%; left: 20%; animation-delay: -6s; }
.jelly5 { top: 48%; left: 47%; animation-delay: -3s; }
.jelly6 { top: 12%; left: 88%; animation-delay: -5s; }

@keyframes jellyMove {
    0% {
        transform: translate3d(0,0,0) rotate(0deg) scale(0.9);
        border-radius: 22px;
    }
    25% {
        transform: translate3d(35px,-35px,20px) rotate(90deg) scale(1.12);
        border-radius: 35px;
    }
    50% {
        transform: translate3d(-20px,-75px,40px) rotate(180deg) scale(0.95);
        border-radius: 28px;
    }
    75% {
        transform: translate3d(-45px,20px,10px) rotate(270deg) scale(1.15);
        border-radius: 38px;
    }
    100% {
        transform: translate3d(0,0,0) rotate(360deg) scale(0.9);
        border-radius: 22px;
    }
}

.nq-orb {
    position: absolute;
    width: 125px;
    height: 125px;
    border-radius: 50%;
    background: radial-gradient(
        circle at 30% 30%,
        #c8ffff,
        #388bff 40%,
        rgba(100, 30, 255, 0.12)
    );
    opacity: 0.45;
    box-shadow: 0 0 45px rgba(40, 150, 255, 0.35);
    animation: orbFloat 12s ease-in-out infinite;
}

.orb1 { top: 14%; left: 28%; }
.orb2 { top: 72%; left: 64%; animation-delay: -3s; }
.orb3 { top: 38%; left: 90%; animation-delay: -6s; }
.orb4 { top: 80%; left: 7%; animation-delay: -4s; }

@keyframes orbFloat {
    0%, 100% { transform: translate(0,0) scale(1); }
    50% { transform: translate(45px,-70px) scale(1.25); }
}

.nq-ring {
    position: absolute;
    width: 230px;
    height: 85px;
    border: 2px solid rgba(0, 220, 255, 0.3);
    border-radius: 50%;
    animation: ringSpin 12s linear infinite;
}

.ring1 { top: 22%; left: 62%; }
.ring2 { top: 70%; left: 12%; animation-direction: reverse; }

@keyframes ringSpin {
    from { transform: rotateX(65deg) rotateZ(0deg); }
    to { transform: rotateX(65deg) rotateZ(360deg); }
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 6. ANIMATION SCENE
# =====================================================

def show_scene(logged_in=False):
    if logged_in:
        scene = """
        <div class="nq-scene">
            <div class="jelly-cube jelly1"></div>
            <div class="jelly-cube jelly2"></div>
            <div class="jelly-cube jelly3"></div>
            <div class="jelly-cube jelly4"></div>
            <div class="jelly-cube jelly5"></div>
            <div class="jelly-cube jelly6"></div>
            <div class="nq-orb orb1"></div>
            <div class="nq-orb orb2"></div>
            <div class="nq-orb orb3"></div>
            <div class="nq-ring ring1"></div>
            <div class="nq-ring ring2"></div>
        </div>
        """
    else:
        scene = """
        <div class="nq-scene">
            <div class="nq-orb orb1"></div>
            <div class="nq-orb orb2"></div>
            <div class="nq-orb orb3"></div>
            <div class="nq-orb orb4"></div>
            <div class="nq-ring ring1"></div>
            <div class="nq-ring ring2"></div>
        </div>
        """

    st.markdown(scene, unsafe_allow_html=True)


# =====================================================
# 7. QUESTION GENERATOR
# =====================================================

def make_options(correct):
    options = {int(correct)}

    while len(options) < 4:
        difference = random.choice(
            [-10, -7, -5, -3, -2, -1, 1, 2, 3, 5, 7, 10]
        )
        options.add(int(correct) + difference)

    result = list(options)
    random.shuffle(result)

    return [str(x) for x in result]


def generate_question(topic, difficulty):
    difficulty = max(1, min(5, difficulty))

    if topic == "Basic Mathematics":
        if difficulty == 1:
            a, b = random.randint(2, 10), random.randint(2, 10)
            question, correct = f"What is {a} + {b}?", a + b

        elif difficulty == 2:
            a, b = random.randint(10, 30), random.randint(2, 10)
            question, correct = f"What is {a} × {b}?", a * b

        elif difficulty == 3:
            a, b = random.randint(20, 80), random.randint(2, 15)
            question, correct = f"What is {a} + {b} × 2?", a + b * 2

        elif difficulty == 4:
            a, b = random.randint(10, 30), random.randint(2, 12)
            question, correct = f"What is ({a} × {b}) - {b}?", (a * b) - b

        else:
            a = random.randint(10, 30)
            b = random.randint(2, 12)
            c = random.randint(2, 10)
            question = f"What is ({a} × {b}) + ({c} × 2)?"
            correct = (a * b) + (c * 2)

        explanation = f"The correct calculation gives {correct}."

    elif topic == "Algebra":
        x = random.randint(2, 12)

        if difficulty == 1:
            b = random.randint(1, 10)
            question = f"If x + {b} = {x + b}, find x."

        elif difficulty == 2:
            a, b = random.randint(2, 5), random.randint(1, 10)
            question = f"Solve for x: {a}x + {b} = {a*x+b}"

        elif difficulty == 3:
            a, b = random.randint(2, 6), random.randint(2, 12)
            question = f"Solve for x: {a}x - {b} = {a*x-b}"

        elif difficulty == 4:
            a, b = random.randint(2, 5), random.randint(1, 8)
            question = f"Solve for x: {a}(x + {b}) = {a*(x+b)}"

        else:
            a, b, c = (
                random.randint(2, 5),
                random.randint(1, 10),
                random.randint(1, 10)
            )
            result = a * x + b - c
            question = f"Solve for x: {a}x + {b} - {c} = {result}"

        correct = x
        explanation = f"After simplifying the equation, x = {correct}."

    else:
        base = random.randint(2, 5)
        power = {
            1: 2,
            2: 3,
            3: 4,
            4: 5
        }.get(difficulty, random.randint(3, 6))

        correct = base ** power
        question = f"What is {base} raised to the power {power}?"

        explanation = (
            f"{base}^{power} means multiplying {base} by itself "
            f"{power} times. The answer is {correct}."
        )

    return {
        "id": str(uuid.uuid4()),
        "topic": topic,
        "difficulty": difficulty,
        "question": question,
        "options": make_options(correct),
        "answer": str(correct),
        "explanation": explanation
    }


# =====================================================
# 8. ADAPTIVE LEARNING ENGINE
# =====================================================

def choose_next_topic():
    counts = {
        topic: sum(
            1 for item in st.session_state.answers
            if item["topic"] == topic
        )
        for topic in TOPICS
    }

    untested = [
        topic for topic in TOPICS
        if counts[topic] == 0
    ]

    if untested:
        return random.choice(untested)

    return min(
        TOPICS,
        key=lambda topic: st.session_state.mastery[topic]
    )


def update_mastery(topic, correct, confidence):
    old = st.session_state.mastery[topic]

    guess_probability = 0.20
    slip_probability = 0.10

    if correct:
        posterior = (
            old * (1 - slip_probability)
        ) / (
            old * (1 - slip_probability)
            + (1 - old) * guess_probability
        )
    else:
        posterior = (
            old * slip_probability
        ) / (
            old * slip_probability
            + (1 - old) * (1 - guess_probability)
        )

    confidence_factor = {
        "Low": 0.75,
        "Medium": 1.0,
        "High": 1.15
    }[confidence]

    if correct and confidence == "Low":
        learn_probability = 0.10
    elif not correct and confidence == "High":
        learn_probability = 0.12
    else:
        learn_probability = 0.20 * confidence_factor

    updated = posterior + (1 - posterior) * learn_probability

    st.session_state.mastery[topic] = max(
        0.05,
        min(0.99, updated)
    )

    current = st.session_state.difficulty[topic]

    if correct:
        if confidence in ["High", "Medium"]:
            st.session_state.difficulty[topic] = min(5, current + 1)
    else:
        st.session_state.difficulty[topic] = max(1, current - 1)


def confidence_interpretation(correct, confidence):
    if correct and confidence == "High":
        return (
            "Strong understanding signal",
            "You answered correctly and felt confident. "
            "NEXTQ-AI can gradually increase the challenge."
        )

    if correct and confidence == "Medium":
        return (
            "Developing understanding",
            "Your answer is correct. A little more practice "
            "can make this concept more secure."
        )

    if correct and confidence == "Low":
        return (
            "Possible lucky guess",
            "Your answer is correct, but your confidence is low. "
            "NEXTQ-AI will reinforce this concept."
        )

    if not correct and confidence == "High":
        return (
            "Possible misconception",
            "You felt confident but selected an incorrect answer. "
            "Review the explanation carefully."
        )

    return (
        "Needs guided practice",
        "Your answer was incorrect and confidence was low. "
        "NEXTQ-AI will reduce the challenge and support the fundamentals."
    )


def update_revision_schedule(topic):
    topic_items = [
        a for a in st.session_state.answers
        if a["topic"] == topic
    ]

    if not topic_items:
        return

    accuracy = (
        sum(a["correct"] for a in topic_items)
        / len(topic_items)
    )

    if accuracy < 0.50:
        interval = 1
    elif accuracy < 0.80:
        interval = 3
    else:
        interval = 7

    st.session_state.revision_schedule[topic] = (
        date.today() + timedelta(days=interval)
    ).isoformat()


# =====================================================
# 9. AI VIRTUAL TEACHER
# =====================================================

def nextq_virtual_teacher():
    st.title("🤖 AI Virtual Teacher")

    st.markdown("""
    <div class="nq-card">
        <h2>Meet Your Personal AI Teacher</h2>
        <p>Ask questions about mathematics, programming, AI, science,
        engineering, DBMS, operating systems and more.</p>
        <h3 class="nq-highlight">Learn anything. One question at a time.</h3>
    </div>
    """, unsafe_allow_html=True)

    st.caption(
        "Powered by Gemini AI. Your teacher can answer a broad range of questions."
    )

    for message in st.session_state.teacher_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    with st.form("virtual_teacher_form", clear_on_submit=True):
        question = st.text_input(
            "Ask your AI Teacher",
            placeholder="Example: Explain Machine Learning with an example..."
        )

        submitted = st.form_submit_button(
            "Ask Teacher 🤖",
            use_container_width=True
        )

    if submitted:
        if not question.strip():
            st.warning("Please enter your question.")
        else:
            st.session_state.teacher_history.append({
                "role": "user",
                "content": question.strip()
            })

            with st.spinner("Your AI Teacher is preparing an explanation..."):
                try:
                    answer = get_ai_tutor_reply(
                        st.session_state.teacher_history
                    )

                    st.session_state.teacher_history.append({
                        "role": "assistant",
                        "content": answer
                    })

                except Exception as error:
                    st.session_state.teacher_history.append({
                        "role": "assistant",
                        "content": (
                            "I couldn't generate an answer. "
                            "Please check your Gemini API configuration.\n\n"
                            f"**Details:** {error}"
                        )
                    })

            st.rerun()

    if st.session_state.teacher_history:
        if st.button(
            "🗑️ Clear Teacher Conversation",
            key="clear_teacher_chat"
        ):
            st.session_state.teacher_history = []
            st.rerun()


# =====================================================
# 10. ACHIEVEMENT CERTIFICATE GENERATOR
# =====================================================

def nextq_certificate():
    st.title("🏆 Achievement Certificate Generator")

    st.markdown("""
    <div class="nq-card">
        <h2>Celebrate Your Learning Journey!</h2>
        <p>Generate a personalized NEXTQ-AI achievement certificate
        and download it as an HTML file.</p>
    </div>
    """, unsafe_allow_html=True)

    student_name = st.text_input(
        "Student Name",
        value=st.session_state.get("student_name", "Student"),
        key="certificate_student_name"
    )

    achievement = st.selectbox(
        "Select Your Achievement",
        [
            "Completed Learning Assessment",
            "Learning Champion",
            "Gamified Learning Arena Champion",
            "Consistent Learner"
        ],
        key="certificate_achievement"
    )

    if st.button(
        "🏆 Generate My Certificate",
        key="generate_certificate"
    ):
        if not student_name.strip():
            st.warning("Please enter your name.")
        else:
            safe_name = escape(student_name.strip())
            safe_achievement = escape(achievement)
            certificate_date = date.today().strftime("%d %B %Y")

            certificate = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>NEXTQ-AI Achievement Certificate</title>
<style>
body {{
    background: #10172a;
    color: #ffffff;
    font-family: Arial, sans-serif;
    text-align: center;
    padding: 35px;
}}
.certificate {{
    background: #ffffff;
    color: #172554;
    border: 12px double #d4a017;
    padding: 45px 20px;
    max-width: 850px;
    margin: auto;
}}
h1 {{
    color: #b8860b;
    font-size: 42px;
}}
h2 {{
    font-size: 30px;
}}
.award {{
    font-size: 22px;
    margin: 30px;
    color: #7046d6;
}}
.date {{
    font-size: 16px;
}}
</style>
</head>
<body>
<div class="certificate">
    <h1>🏆 CERTIFICATE OF ACHIEVEMENT</h1>
    <p>This certificate is proudly presented to</p>
    <h2>{safe_name}</h2>
    <p>For successfully achieving</p>
    <div class="award"><b>{safe_achievement}</b></div>
    <p>Keep learning. Keep growing. Keep achieving!</p>
    <br><br>
    <p>________________________</p>
    <p>NEXTQ-AI Learning Platform</p>
    <p class="date">{certificate_date}</p>
</div>
</body>
</html>
"""

            st.components.v1.html(
                certificate,
                height=520,
                scrolling=True
            )

            st.download_button(
                "⬇️ Download Your Certificate",
                data=certificate,
                file_name="NEXTQ_AI_Certificate.html",
                mime="text/html",
                key="download_certificate"
            )

            st.success("Your certificate is ready!")


# =====================================================
# 11. LOGIN PAGE
# =====================================================

if not st.session_state.logged_in:

    show_scene(logged_in=False)

    st.markdown("""
    <div class="login-card">
        <h1 style="text-align:center;">🧠 NEXTQ-AI</h1>
        <h3 style="text-align:center;color:#70eaff;">
            Adaptive Personalized Learning
        </h3>
        <p style="text-align:center;">
            Learn smarter. Improve faster. Discover your learning potential.
        </p>
    </div>
    """, unsafe_allow_html=True)

    _, login_col, _ = st.columns([1, 2, 1])

    with login_col:
        st.markdown("### 🔐 Student Login")

        with st.form("login_form"):
            email = st.text_input(
                "Email address",
                placeholder="student@example.com"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password"
            )

            login_button = st.form_submit_button(
                "Login to NEXTQ-AI 🚀"
            )

        if login_button:
            valid_email = (
                "@" in email
                and "." in email.split("@")[-1]
                and " " not in email
            )

            if not valid_email:
                st.error("Please enter a valid email address.")

            elif len(password) < 6:
                st.error("Password must contain at least 6 characters.")

            else:
                st.session_state.logged_in = True
                st.session_state.email = email.strip()

                name_part = email.split("@")[0]

                st.session_state.student_name = (
                    name_part.replace(".", " ")
                    .replace("_", " ")
                    .title()
                )

                st.session_state.page = "Home Dashboard"
                st.session_state.page_history = []

                st.rerun()

        st.markdown(
            '<p class="small-note">Demo login: use a valid email '
            'and a password with at least 6 characters.</p>',
            unsafe_allow_html=True
        )


# =====================================================
# 12. LOGGED-IN APPLICATION
# =====================================================

else:

    show_scene(logged_in=True)

    # -------------------------------------------------
    # SIDEBAR
    # -------------------------------------------------

    with st.sidebar:
        st.markdown("# 🧠 NEXTQ-AI")
        st.markdown("### Adaptive Learning")
        st.divider()

        st.write(
            f"Welcome, **{st.session_state.student_name}**"
        )

        nav_items = [
            ("🏠 Home Dashboard", "Home Dashboard"),
            ("📝 Student Assessment", "Student Assessment"),
            ("📊 Results", "Results"),
            ("🧬 Learning DNA", "Learning DNA"),
            ("🪞 Learning Digital Twin", "Learning Digital Twin"),
            ("🧭 AI Learning Path", "AI Learning Path"),
            ("📈 Performance Prediction", "Performance Prediction"),
            ("⏰ Smart Revision", "Smart Revision"),
            ("🤖 AI Virtual Teacher", "AI Virtual Teacher"),
            ("🏆 Achievement Certificate", "Achievement Certificate")
        ]

        for label, target in nav_items:
            if st.button(
                label,
                key=f"nav_{target}",
                use_container_width=True
            ):
                navigate(target)
                st.rerun()

        st.divider()

        if st.button("⬅️ Back to Previous Page", key="nav_back"):
            go_back()
            st.rerun()

        if st.button("🔄 Restart Assessment", key="nav_restart"):
            restart_assessment()
            st.rerun()

        if st.button("🚪 Logout", key="nav_logout"):
            logout()

    page = st.session_state.page

    page_navigation(page, "top")

    # =================================================
    # 13. HOME DASHBOARD
    # =================================================

    if page == "Home Dashboard":

        st.title("🧠 NEXTQ-AI")
        st.subheader("Adaptive Personalized Learning")

        st.markdown(
            f"### Welcome, **{st.session_state.student_name}** 👋"
        )

        st.markdown("""
        <div class="nq-card">
            <h2>Welcome to your intelligent learning journey.</h2>
            <p>NEXTQ-AI adapts question difficulty using your answers
            and confidence, tracks topic mastery, and recommends
            what to learn and revise next.</p>
            <h3 class="nq-highlight">Learn smarter. Grow faster.</h3>
        </div>
        """, unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)

        col1.metric("Assessment Questions", TOTAL_QUESTIONS)
        col2.metric("Learning Topics", len(TOPICS))
        col3.metric("Adaptive Levels", "1–5")

        st.markdown("### 🚀 Start Your Learning Journey")

        if st.button("Start Learning →", key="start_learning"):
            navigate("Student Assessment")
            st.rerun()

        if st.session_state.answers:
            st.info(
                f"You have answered {len(st.session_state.answers)} "
                f"out of {TOTAL_QUESTIONS} questions."
            )

            if st.button(
                "Continue Assessment",
                key="continue_assessment"
            ):
                navigate("Student Assessment")
                st.rerun()

        st.divider()

        st.markdown("### 🌟 Explore All NEXTQ-AI Features")

        dashboard_features = [
            (
                "🏠 Home Dashboard",
                "Home Dashboard",
                "Your central learning workspace."
            ),
            (
                "📝 Student Assessment",
                "Student Assessment",
                "Take adaptive questions."
            ),
            (
                "📊 Results",
                "Results",
                "Review your performance."
            ),
            (
                "🧬 Learning DNA",
                "Learning DNA",
                "Discover your learning strengths."
            ),
            (
                "🪞 Learning Digital Twin",
                "Learning Digital Twin",
                "Simulate learning progress."
            ),
            (
                "🧭 AI Learning Path",
                "AI Learning Path",
                "Follow your personalized learning plan."
            ),
            (
                "📈 Performance Prediction",
                "Performance Prediction",
                "View your learning estimate."
            ),
            (
                "⏰ Smart Revision",
                "Smart Revision",
                "Review topics at the right time."
            ),
            (
                "🤖 AI Virtual Teacher",
                "AI Virtual Teacher",
                "Ask questions and learn concepts."
            ),
            (
                "🏆 Achievement Certificate",
                "Achievement Certificate",
                "Generate your achievement certificate."
            )
        ]

        feature_columns = st.columns(2)

        for index, (heading, target, description) in enumerate(
            dashboard_features
        ):

            with feature_columns[index % 2]:

                st.markdown(
                    f'<div class="nq-card">'
                    f'<h3>{heading}</h3>'
                    f'<p>{description}</p>'
                    f'</div>',
                    unsafe_allow_html=True
                )

                if st.button(
                    f"Open {target} →",
                    key=f"dashboard_open_{index}",
                    use_container_width=True
                ):
                    navigate(target)
                    st.rerun()

    # =================================================
    # 14. STUDENT ASSESSMENT
    # =================================================

    elif page == "Student Assessment":

        st.title("📝 Confidence-Aware Student Assessment")

        st.write(
            "Answer each question, then rate how confident you feel. "
            "NEXTQ-AI uses both signals to personalize your next step."
        )

        completed = len(st.session_state.answers)

        st.progress(completed / TOTAL_QUESTIONS)

        st.caption(
            f"Question progress: {completed}/{TOTAL_QUESTIONS}"
        )

        if completed >= TOTAL_QUESTIONS:

            st.success("Assessment completed successfully! 🎉")

            if st.button("View My Results →", key="view_results"):
                navigate("Results")
                st.rerun()

        elif st.session_state.feedback is not None:

            feedback = st.session_state.feedback

            if feedback["correct"]:
                st.success("🎉 Correct answer!")
            else:
                st.error("Not quite right. Keep learning!")

            st.write(f"**Your answer:** {feedback['selected']}")
            st.write(f"**Correct answer:** {feedback['answer']}")

            st.info(
                f"**Explanation:** {feedback['explanation']}"
            )

            st.write(
                f"**Your confidence:** {feedback['confidence']}"
            )

            st.markdown(
                f"**Analysis: {feedback['analysis_title']}**"
            )

            st.info(feedback["analysis_text"])

            st.caption(
                f"Topic: {feedback['topic']} | "
                f"Difficulty: {feedback['difficulty']}/5"
            )

            st.write(
                f"**Next step:** {feedback['next_step']}"
            )

            if st.button(
                "Continue to Next Question →",
                key="next_question"
            ):
                st.session_state.feedback = None
                st.session_state.current_question = None
                st.rerun()

        else:

            if st.session_state.current_question is None:
                topic = choose_next_topic()
                difficulty = st.session_state.difficulty[topic]

                st.session_state.current_question = generate_question(
                    topic,
                    difficulty
                )

            question = st.session_state.current_question

            st.markdown(f"""
            <div class="nq-card">
                <h3>Question {completed + 1} of {TOTAL_QUESTIONS}</h3>
                <p class="nq-highlight">
                    {question['topic']} |
                    Difficulty {question['difficulty']}/5
                </p>
                <h2>{question['question']}</h2>
            </div>
            """, unsafe_allow_html=True)

            selected = st.radio(
                "Choose your answer:",
                question["options"],
                index=None,
                key=f"answer_{question['id']}"
            )

            confidence = st.radio(
                "How confident are you about your answer?",
                [
                    "Low — I am guessing",
                    "Medium — I am somewhat sure",
                    "High — I am very sure"
                ],
                index=None,
                key=f"confidence_{question['id']}"
            )

            if st.button(
                "Submit Answer & Confidence",
                key=f"submit_{question['id']}"
            ):

                if selected is None:
                    st.warning("Please select an answer first.")

                elif confidence is None:
                    st.warning("Please select your confidence level.")

                else:

                    confidence_level = confidence.split(" — ")[0]
                    is_correct = selected == question["answer"]

                    analysis_title, analysis_text = (
                        confidence_interpretation(
                            is_correct,
                            confidence_level
                        )
                    )

                    update_mastery(
                        question["topic"],
                        is_correct,
                        confidence_level
                    )

                    if is_correct and confidence_level == "High":
                        next_step = "Try a more challenging question."

                    elif is_correct and confidence_level == "Low":
                        next_step = (
                            "Practise one more question on this concept."
                        )

                    elif not is_correct and confidence_level == "High":
                        next_step = (
                            "Review the concept carefully."
                        )

                    else:
                        next_step = (
                            "Review the explanation and practise an easier question."
                        )

                    record = {
                        "question": question["question"],
                        "topic": question["topic"],
                        "difficulty": question["difficulty"],
                        "selected": selected,
                        "answer": question["answer"],
                        "correct": is_correct,
                        "confidence": confidence_level,
                        "explanation": question["explanation"],
                        "analysis": analysis_title
                    }

                    st.session_state.answers.append(record)

                    update_revision_schedule(question["topic"])

                    st.session_state.feedback = {
                        "correct": is_correct,
                        "selected": selected,
                        "answer": question["answer"],
                        "explanation": question["explanation"],
                        "topic": question["topic"],
                        "difficulty": question["difficulty"],
                        "confidence": confidence_level,
                        "analysis_title": analysis_title,
                        "analysis_text": analysis_text,
                        "next_step": next_step
                    }

                    st.rerun()

    # =================================================
    # 15. AI VIRTUAL TEACHER
    # =================================================

    elif page == "AI Virtual Teacher":
        nextq_virtual_teacher()

    # =================================================
    # 16. ACHIEVEMENT CERTIFICATE
    # =================================================

    elif page == "Achievement Certificate":
        nextq_certificate()

    # =================================================
    # 17. RESULTS
    # =================================================

    elif page == "Results":

        st.title("📊 Your Assessment Results")

        answers = st.session_state.answers

        if not answers:

            st.info("Complete the assessment to view your results.")

            if st.button("Start Assessment", key="results_start"):
                navigate("Student Assessment")
                st.rerun()

        else:

            correct_count = sum(
                1 for item in answers if item["correct"]
            )

            total = len(answers)
            accuracy = (correct_count / total) * 100

            high_confidence = sum(
                1 for a in answers if a["confidence"] == "High"
            )

            medium_confidence = sum(
                1 for a in answers if a["confidence"] == "Medium"
            )

            low_confidence = sum(
                1 for a in answers if a["confidence"] == "Low"
            )

            correct_low = sum(
                1 for a in answers
                if a["correct"] and a["confidence"] == "Low"
            )

            incorrect_high = sum(
                1 for a in answers
                if not a["correct"] and a["confidence"] == "High"
            )

            confidence_score = (
                high_confidence * 100
                + medium_confidence * 65
                + low_confidence * 35
            ) / total

            if total < TOTAL_QUESTIONS:
                st.info(
                    f"Assessment in progress: {total}/{TOTAL_QUESTIONS} questions answered."
                )

            if accuracy >= 80:
                level = "Advanced Learner"
                description = (
                    "Excellent performance! You are demonstrating strong understanding."
                )

            elif accuracy >= 60:
                level = "Proficient Learner"
                description = (
                    "Good work! You have a solid understanding of many concepts."
                )

            elif accuracy >= 40:
                level = "Developing Learner"
                description = (
                    "You are making progress. More practice will strengthen your understanding."
                )

            else:
                level = "Beginner Learner"
                description = (
                    "Start with the fundamentals and build your understanding step by step."
                )

            c1, c2, c3 = st.columns(3)

            c1.metric("Correct Answers", f"{correct_count}/{total}")
            c2.metric("Accuracy", f"{accuracy:.1f}%")
            c3.metric("Confidence Index", f"{confidence_score:.0f}/100")

            st.markdown(
                f'<div class="nq-card"><h2>🌟 {level}</h2>'
                f'<p>{description}</p></div>',
                unsafe_allow_html=True
            )

            st.markdown("### 🧠 Confidence Analysis")

            conf_cols = st.columns(3)

            conf_cols[0].metric("High confidence", high_confidence)
            conf_cols[1].metric("Medium confidence", medium_confidence)
            conf_cols[2].metric("Low confidence", low_confidence)

            insight_cols = st.columns(2)

            with insight_cols[0]:
                st.markdown("#### Correct but uncertain")
                st.metric("Correct + Low confidence", correct_low)
                st.caption(
                    "These answers may be correct guesses or concepts that need reinforcement."
                )

            with insight_cols[1]:
                st.markdown("#### Confident errors")
                st.metric("Incorrect + High confidence", incorrect_high)
                st.caption(
                    "Review these concepts first."
                )

            st.markdown("### Topic-wise Mastery")

            for topic in TOPICS:
                value = st.session_state.mastery[topic]
                st.write(f"**{topic} — {value * 100:.1f}%**")
                st.progress(value)

            st.markdown("### Answer Review")

            for index, item in enumerate(answers, start=1):

                with st.expander(
                    f"Question {index}: {item['question']}"
                ):

                    st.write(
                        f"Topic: {item['topic']} | "
                        f"Difficulty: {item['difficulty']}/5"
                    )

                    st.write(
                        f"Your answer: {item['selected']} | "
                        f"Correct answer: {item['answer']}"
                    )

                    st.write(
                        f"Confidence: {item['confidence']}"
                    )

                    if item["correct"]:
                        st.success("Correct")
                    else:
                        st.error("Incorrect")

                    st.info(item["explanation"])
                    st.caption(item["analysis"])

            if total == TOTAL_QUESTIONS:
                st.success("You have completed all five questions.")

            st.caption(
                "Confidence Index is a descriptive indicator based on "
                "self-reported confidence, not a validated academic score."
            )

    # =================================================
    # 18. LEARNING DNA
    # =================================================

    elif page == "Learning DNA":

        st.title("🧬 Your Learning DNA")

        if not st.session_state.answers:

            st.info(
                "Complete the assessment to discover your Learning DNA."
            )

            if st.button("Start Learning", key="dna_start"):
                navigate("Student Assessment")
                st.rerun()

        else:

            st.write(
                "Your Learning DNA summarizes topic mastery, "
                "answer accuracy and self-reported confidence."
            )

            mastery = st.session_state.mastery

            strongest = max(mastery, key=mastery.get)
            weakest = min(mastery, key=mastery.get)

            col1, col2 = st.columns(2)

            with col1:
                st.markdown(
                    f'<div class="nq-card">'
                    f'<h3>🏆 Strongest Topic</h3>'
                    f'<h2 class="nq-highlight">{strongest}</h2>'
                    f'<p>Estimated mastery: {mastery[strongest] * 100:.1f}%</p>'
                    f'</div>',
                    unsafe_allow_html=True
                )

            with col2:
                st.markdown(
                    f'<div class="nq-card">'
                    f'<h3>🎯 Improvement Area</h3>'
                    f'<h2 class="nq-highlight">{weakest}</h2>'
                    f'<p>Estimated mastery: {mastery[weakest] * 100:.1f}%</p>'
                    f'</div>',
                    unsafe_allow_html=True
                )

            st.markdown("### Your Topic Mastery Profile")

            for topic in TOPICS:
                value = mastery[topic]
                st.write(f"**{topic}: {value * 100:.1f}%**")
                st.progress(value)

            st.markdown("### Confidence Pattern by Topic")

            for topic in TOPICS:

                topic_answers = [
                    a for a in st.session_state.answers
                    if a["topic"] == topic
                ]

                if topic_answers:

                    correct_rate = (
                        sum(a["correct"] for a in topic_answers)
                        / len(topic_answers) * 100
                    )

                    high_rate = (
                        sum(a["confidence"] == "High" for a in topic_answers)
                        / len(topic_answers) * 100
                    )

                    st.write(
                        f"**{topic}** — accuracy {correct_rate:.0f}% "
                        f"· high-confidence responses {high_rate:.0f}%"
                    )

            st.markdown("### Personalized Recommendations")

            for topic in TOPICS:

                value = mastery[topic]

                topic_answers = [
                    a for a in st.session_state.answers
                    if a["topic"] == topic
                ]

                confident_errors = sum(
                    not a["correct"] and a["confidence"] == "High"
                    for a in topic_answers
                )

                uncertain_correct = sum(
                    a["correct"] and a["confidence"] == "Low"
                    for a in topic_answers
                )

                if confident_errors:

                    st.warning(
                        f"**{topic}:** Review the reasoning behind "
                        "your confident incorrect answers."
                    )

                elif uncertain_correct:

                    st.info(
                        f"**{topic}:** Reinforce the basics with "
                        "a few practice questions."
                    )

                elif value < 0.40:

                    st.warning(
                        f"**{topic}:** Revise the basics and practise beginner-level questions."
                    )

                elif value < 0.70:

                    st.info(
                        f"**{topic}:** Continue practising medium-level questions."
                    )

                else:

                    st.success(
                        f"**{topic}:** You are doing well. Try challenging questions."
                    )

            st.caption(
                "Learning DNA values are estimates from this short assessment."
            )

    # =================================================
    # 19. LEARNING DIGITAL TWIN
    # =================================================

    elif page == "Learning Digital Twin":

        st.title("🪞 Learning Digital Twin")

        st.write(
            "Explore how additional practice might improve your learning profile."
        )

        if not st.session_state.answers:

            st.info(
                "Complete the assessment first to create your Learning Digital Twin."
            )

            if st.button("Start Assessment", key="twin_start"):
                navigate("Student Assessment")
                st.rerun()

        else:

            if st.session_state.twin_mastery is None:
                st.session_state.twin_mastery = copy.deepcopy(
                    st.session_state.mastery
                )

            st.markdown("""
            <div class="nq-card">
                <h2>🧠 Your Personal Learning Model</h2>
                <p>This digital twin starts with your estimated mastery.
                Use the simulation to explore possible progress.</p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("### Current Digital Twin Mastery")

            for topic in TOPICS:
                value = st.session_state.twin_mastery[topic]
                st.write(f"**{topic}: {value * 100:.1f}%**")
                st.progress(value)

            st.markdown("### Simulate a Practice Session")

            selected_topic = st.selectbox(
                "Choose a topic to practise",
                TOPICS,
                key="twin_topic"
            )

            practice_sessions = st.slider(
                "Number of simulated practice sessions",
                min_value=1,
                max_value=10,
                value=3
            )

            if st.button(
                "Run Learning Simulation",
                key="run_twin"
            ):

                for _ in range(practice_sessions):

                    old = st.session_state.twin_mastery[selected_topic]

                    st.session_state.twin_mastery[selected_topic] = min(
                        0.99,
                        old + (1 - old) * 0.08
                    )

                st.session_state.twin_sessions += practice_sessions

                st.rerun()

            st.markdown("### Simulated Progress")

            before = st.session_state.mastery[selected_topic]
            after = st.session_state.twin_mastery[selected_topic]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Assessment Mastery",
                f"{before * 100:.1f}%"
            )

            col2.metric(
                "Simulated Mastery",
                f"{after * 100:.1f}%"
            )

            col3.metric(
                "Simulated Sessions",
                st.session_state.twin_sessions
            )

            progress_data = pd.DataFrame({
                "Stage": ["Assessment", "Digital Twin"],
                "Mastery": [before * 100, after * 100]
            })

            st.bar_chart(progress_data.set_index("Stage"))

            st.caption(
                "This is an illustrative simulation, not a guaranteed prediction."
            )

            if st.button("Reset Digital Twin", key="reset_twin"):

                st.session_state.twin_mastery = copy.deepcopy(
                    st.session_state.mastery
                )

                st.session_state.twin_sessions = 0

                st.rerun()

    # =================================================
    # 20. AI LEARNING PATH
    # =================================================

    elif page == "AI Learning Path":

        st.title("🧭 AI Personalized Learning Path")

        st.write(
            "NEXTQ-AI recommends a learning sequence using your "
            "topic mastery, accuracy and confidence signals."
        )

        if not st.session_state.answers:

            st.info(
                "Complete at least part of the assessment to generate your path."
            )

            if st.button("Start Assessment", key="path_start"):
                navigate("Student Assessment")
                st.rerun()

        else:

            path_items = []

            for topic in TOPICS:

                topic_answers = [
                    a for a in st.session_state.answers
                    if a["topic"] == topic
                ]

                topic_accuracy = (
                    sum(a["correct"] for a in topic_answers)
                    / len(topic_answers) * 100
                ) if topic_answers else 0

                confident_errors = sum(
                    not a["correct"] and a["confidence"] == "High"
                    for a in topic_answers
                )

                uncertain_correct = sum(
                    a["correct"] and a["confidence"] == "Low"
                    for a in topic_answers
                )

                if not topic_answers:

                    priority = 1
                    action = "Take a diagnostic practice set"
                    reason = "This topic has not been assessed yet."

                elif confident_errors:

                    priority = 1
                    action = (
                        "Review worked examples and retry basic questions"
                    )
                    reason = (
                        "A confident incorrect response was recorded."
                    )

                elif topic_accuracy < 50:

                    priority = 1
                    action = (
                        "Revise fundamentals and complete beginner practice"
                    )
                    reason = "Your current accuracy is below 50%."

                elif uncertain_correct or topic_accuracy < 80:

                    priority = 2
                    action = (
                        "Practise guided examples and medium-level questions"
                    )
                    reason = "Your understanding may need reinforcement."

                else:

                    priority = 3
                    action = (
                        "Attempt advanced problems and mixed-topic practice"
                    )
                    reason = "Your current answers show stronger performance."

                path_items.append({
                    "priority": priority,
                    "topic": topic,
                    "action": action,
                    "reason": reason,
                    "accuracy": topic_accuracy
                })

            path_items.sort(
                key=lambda item: (
                    item["priority"],
                    item["accuracy"]
                )
            )

            st.markdown("### Your Recommended Sequence")

            for index, item in enumerate(path_items, start=1):

                st.markdown(f"""
                <div class="nq-card">
                    <h3>Step {index} · {item['topic']}</h3>
                    <p class="nq-highlight">
                        Recommended action: {item['action']}
                    </p>
                    <p>{item['reason']}</p>
                    <p>Observed accuracy: {item['accuracy']:.0f}%</p>
                </div>
                """, unsafe_allow_html=True)

            st.info(
                "Recommendations are rule-based in this prototype "
                "and update when you complete more questions."
            )

    # =================================================
    # 21. PERFORMANCE PREDICTION
    # =================================================

    elif page == "Performance Prediction":

        st.title("📈 Student Performance Prediction")

        st.write(
            "A learning estimate based on your current assessment results."
        )

        answers = st.session_state.answers

        if not answers:

            st.info(
                "Complete the assessment to view your performance estimate."
            )

            if st.button("Start Assessment", key="prediction_start"):
                navigate("Student Assessment")
                st.rerun()

        else:

            total = len(answers)

            accuracy = (
                sum(a["correct"] for a in answers) / total * 100
            )

            confidence_values = {
                "Low": 35,
                "Medium": 65,
                "High": 100
            }

            avg_confidence = (
                sum(
                    confidence_values[a["confidence"]]
                    for a in answers
                ) / total
            )

            mastery_average = (
                sum(st.session_state.mastery.values())
                / len(TOPICS) * 100
            )

            learning_indicator = (
                accuracy * 0.60
                + mastery_average * 0.25
                + avg_confidence * 0.15
            )

            estimated_band_low = max(
                0,
                min(100, learning_indicator - 10)
            )

            estimated_band_high = max(
                0,
                min(100, learning_indicator + 10)
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Current Accuracy",
                f"{accuracy:.1f}%"
            )

            col2.metric(
                "Average Confidence",
                f"{avg_confidence:.0f}/100"
            )

            col3.metric(
                "Learning Indicator",
                f"{learning_indicator:.1f}/100"
            )

            st.markdown(f"""
            <div class="nq-card">
                <h2>Estimated Learning Range</h2>
                <h1 class="nq-highlight">
                    {estimated_band_low:.0f}% – {estimated_band_high:.0f}%
                </h1>
                <p>This is a heuristic summary of current performance,
                not an exam-score forecast.</p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("### Topic-Level Outlook")

            for topic in TOPICS:

                topic_answers = [
                    a for a in answers
                    if a["topic"] == topic
                ]

                if topic_answers:

                    topic_accuracy = (
                        sum(a["correct"] for a in topic_answers)
                        / len(topic_answers) * 100
                    )

                    st.write(
                        f"**{topic}:** observed accuracy "
                        f"{topic_accuracy:.0f}% · estimated mastery "
                        f"{st.session_state.mastery[topic] * 100:.1f}%"
                    )

                    st.progress(st.session_state.mastery[topic])

                else:

                    st.write(
                        f"**{topic}:** Not enough assessment data yet."
                    )

            st.caption(
                "Five questions are too few for a reliable academic prediction."
            )

    # =================================================
    # 22. SMART REVISION
    # =================================================

    elif page == "Smart Revision":

        st.title("⏰ Smart Revision Reminder")

        st.write(
            "A spaced-revision planner that suggests when to revisit topics."
        )

        if not st.session_state.answers:

            st.info(
                "Complete at least one assessment question to create reminders."
            )

            if st.button("Start Assessment", key="revision_start"):
                navigate("Student Assessment")
                st.rerun()

        else:

            for topic in TOPICS:

                topic_answers = [
                    a for a in st.session_state.answers
                    if a["topic"] == topic
                ]

                if (
                    topic_answers
                    and topic not in st.session_state.revision_schedule
                ):
                    update_revision_schedule(topic)

            today = date.today()
            due_rows = []

            for topic in TOPICS:

                topic_answers = [
                    a for a in st.session_state.answers
                    if a["topic"] == topic
                ]

                if not topic_answers:

                    due_rows.append({
                        "Topic": topic,
                        "Revision date": "Not scheduled",
                        "Status": "Not assessed",
                        "Accuracy": "—"
                    })

                    continue

                due_date = date.fromisoformat(
                    st.session_state.revision_schedule[topic]
                )

                accuracy = (
                    sum(a["correct"] for a in topic_answers)
                    / len(topic_answers) * 100
                )

                if due_date <= today:
                    status = "Due now"
                else:
                    status = (
                        f"In {(due_date - today).days} day(s)"
                    )

                due_rows.append({
                  "Topic": topic,
                  "Revision date": due_date.strftime("%d %B %Y"),
                  "Status": status,
                  "Accuracy": f"{accuracy:.0f}%"
})
