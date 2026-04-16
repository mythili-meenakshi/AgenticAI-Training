"""Shared components across different pages - in our case different agents
common code is placed here"""

import streamlit as st

def render_report_output(result:dict) -> None:
#Block to display the error in RED
    if result.get("errors"):
        for error in result["errors"]:
            st.error(error)
        return

    st.success("Agent Pipeline completed successfully")

    #Retrive the steps completed and display to the user
    steps=result.get("steps_completed",[])
    if steps:
        st.caption(f"Steps completed successfully: {', '.join(steps)}")

    #Present the result to the user
    report_text=result.get("summary_report","") or result.get("incident_report")

    tab1,tab2=st.tabs(["Report","Raw Data"])

    with tab1:
        st.markdown(report_text, unsafe_allow_html=True)
    with tab2:
        st.json(result)

    if report_text:
        st.download_button(
            label="Download Report",
            data=report_text,
            file_name="report.txt",
            mime="text/plain"
        )