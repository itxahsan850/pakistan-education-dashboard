import matplotlib.pyplot as plt
import streamlit as st
import charts
from filters import apply_filters, clean, column_types, load_raw

st.set_page_config(page_title="Pakistan Education Dashboard", layout="wide")


@st.cache_data
def get_data():
    return clean(load_raw())


def show(fig):
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def pick(label, options, preferred):
    index = options.index(preferred) if preferred in options else 0
    return st.selectbox(label, options, index=index)


try:
    df, report = get_data()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()
dates, nums, cats = column_types(df)

st.title("Pakistan Education Trends and Analytics")
st.write("Compare education indicators across Pakistan and over time. Filters on the left update every chart.")

# Changing the key suffix gives every filter widget its default value again
st.session_state.setdefault("v", 0)
v = st.session_state.v
with st.sidebar:
    st.header("Filters")
    if st.button("Reset filters"):
        st.session_state.v += 1
        st.rerun()
    date_col, chosen, isin, ranges = None, None, {}, {}
    if dates:
        date_col = dates[0]
        lo, hi = df[date_col].min().date(), df[date_col].max().date()
        chosen = st.date_input("Date range", (lo, hi), lo, hi, key=f"d{v}")
    first = pick("Category column", cats, None)
    isin[first] = st.multiselect(f"Values of {first}", sorted(df[first].unique()), key=f"c{v}{first}")
    others = [c for c in cats if c != first]
    second = pick("Second column", others, None)
    isin[second] = st.multiselect(f"Values of {second}", sorted(df[second].unique()), key=f"m{v}{second}")
    rcol = pick("Numeric column", nums, None)
    lo, hi = float(df[rcol].min()), float(df[rcol].max())
    if lo < hi:
        ranges[rcol] = st.slider(f"Range of {rcol}", lo, hi, (lo, hi), key=f"r{v}{rcol}")
    search = st.text_input("Search text", key=f"s{v}")

    st.header("Chart columns")
    cat = pick("Category", cats, "market_segment")
    num = pick("Number", nums, None)
    num2 = pick("Second number", nums, None)

data = apply_filters(df, date_col, chosen, isin, ranges, search)
if data.empty:
    st.warning("No records match. Change a filter or press Reset filters.")
    st.stop()

k = st.columns(5)
k[0].metric("Total records", f"{len(data):,}")
k[1].metric(f"Average {num}", f"{data[num].mean():,.2f}")
k[2].metric(f"Highest {num}", f"{data[num].max():,.2f}")
k[3].metric(f"Lowest {num}", f"{data[num].min():,.2f}")
k[4].metric(f"{cat} groups", data[cat].nunique())

overview, trends, spread, links = st.tabs(["Categories", "Trends", "Distributions", "Relationships"])
with overview:
    a, b = st.columns(2)
    with a:
        show(charts.pie(data, cat))
        show(charts.bar(data, cat, num))
    with b:
        show(charts.count(data, cat))
with trends:
    if date_col:
        a, b = st.columns(2)
        with a:
            show(charts.line(data, date_col, num))
        with b:
            show(charts.area(data, date_col, cat))
    else:
        st.info("This dataset has no date column.")
with spread:
    a, b = st.columns(2)
    with a:
        show(charts.histogram(data, num))
        show(charts.violin(data, cat, num))
    with b:
        show(charts.box(data, cat, num))
with links:
    show(charts.scatter(data, num2, num, cat))
    show(charts.heatmap(data, nums[:20]))

with st.expander("Data cleaning steps and filtered data"):
    for step in report:
        st.write("- " + step)
    st.dataframe(data.head(500))
