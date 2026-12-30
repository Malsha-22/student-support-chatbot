"""Run with: streamlit run app.py"""
import streamlit as st
import config
from pipeline import Chatbot

st.set_page_config(page_title="Student Support Chatbot")
st.title("Student Support Chatbot")
st.caption("Preliminary information only. Not diagnosis, therapy or a replacement for a counsellor. "
           "Everything runs on this computer; chats are not saved. Please do not type names or ID numbers.")


@st.cache_resource
def load_bot():
    return Chatbot()


bot = load_bot()
use_ontology = st.sidebar.toggle("Ontology-enhanced retrieval", value=True)
st.sidebar.write(f"Model: `{config.LLM_MODEL}`  \nEmbeddings: `{config.EMBED_MODEL}`")
if st.sidebar.button("Clear chat"):
    st.session_state.clear()

history = st.session_state.setdefault("history", [])


def show(result):
    st.write(result["answer"])
    if result["route"] != "crisis":
        st.caption("If you feel unsafe or are thinking of harming yourself, call 1926 or 1333 "
                   "(24 hours), or 110 in an emergency.")
    for line in result["referrals"]:
        st.info(line)
    if result["sources"]:
        st.markdown("**Sources**\n" + "\n".join(f"- {s}" for s in result["sources"]))
    with st.expander(f"Pipeline trace: {result['route']} in {result['seconds']} s"):
        st.write("Ontology concerns:", result["concerns"], "Related:", result["related"])
        st.code("\n".join(result["facts"]) or "no ontology facts used")
        st.write("Search text:", result.get("search_text", "-"))
        st.table([{"chunk": h["id"], "cosine": round(h["score"], 3), "after ontology": round(h["final"], 3)}
                  for h in result["retrieved"]])
        st.code(result["prompt"] or "no LLM answer prompt for this route", wrap_lines=True)


for query, result in history:
    st.chat_message("user").write(query)
    with st.chat_message("assistant"):
        show(result)

if query := st.chat_input("Ask about studying, exams, university life or support services"):
    st.chat_message("user").write(query)
    pending = st.session_state.pop("pending", None)
    full = f"{pending}. {query}" if pending else query
    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking..."):
                result = bot.ask(full, use_ontology, allow_clarify=pending is None)
        except Exception as error:
            st.error(f"Could not reach the local model. Is Ollama running? ({error})")
            st.warning("I could not check your message. If you are in danger or thinking of harming "
                       "yourself, call 1926 or 1333 (24 hours), or 110 in an emergency.")
            for line in bot.kg.referrals([bot.kg.crisis()]):
                st.info(line)
            st.stop()
        if result["route"] == "clarify":
            st.session_state["pending"] = query
        show(result)
    history.append((query, result))
