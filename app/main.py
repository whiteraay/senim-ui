import streamlit as st

from app.pages.buyer import render_buyer_page
from app.pages.specialist import render_specialist_page


def main() -> None:
    st.set_page_config(page_title="ADAL AI — Know Before You Buy", layout="wide")
    st.sidebar.title("ADAL AI")
    view = st.sidebar.radio("View", ["Buyer View", "Specialist View"], index=0)
    if view == "Buyer View":
        render_buyer_page()
    else:
        render_specialist_page()


if __name__ == "__main__":
    main()
