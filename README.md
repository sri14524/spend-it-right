# Spend It Right (starter)
    pip install pandas numpy scipy scikit-learn streamlit
    python demo_data.py      # SIMULATED data; skip once you have real posts.csv
    python model.py posts.csv
    streamlit run app.py

posts.csv columns: creator_id,date,views,likes,comments,followers,topic

Flow: model.py (Influencer Intel, Trend Scout, Auditor) -> candidates.csv -> planner.py -> app.py

## Still to do before submitting
- Real, permitted data with hidden creator names; record its source and licence.
- LLM goal parsing and explanations.
- LLM-guess baseline on the same features.
- Real brand-fit classification (now only topic exclusion).
- Better trend forecasting, multiple posts per creator.
- Note that follower counts may be recorded after the post date.
- Deploy, write the 5-page report, record the video.
