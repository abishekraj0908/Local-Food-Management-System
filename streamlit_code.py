import streamlit as st
import pandas as pd
import sqlite3

# Database Connection

DB_PATH = "fwms.db"  

def run_query(query, params=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(query, params or ())
    result = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    conn.close()
    return pd.DataFrame(result, columns=columns)

# Sidebar Filters

st.sidebar.header("🔍 Filters")

city_list = run_query("SELECT DISTINCT City FROM providers UNION SELECT DISTINCT City FROM receivers")["City"].dropna().tolist()
provider_list = run_query("SELECT DISTINCT Name FROM providers")["Name"].dropna().tolist()
food_type_list = run_query("SELECT DISTINCT Food_Type FROM food_listings")["Food_Type"].dropna().tolist()
meal_type_list = run_query("SELECT DISTINCT Meal_Type FROM food_listings")["Meal_Type"].dropna().tolist()

selected_city = st.sidebar.selectbox("City", ["All"] + city_list)
selected_provider = st.sidebar.selectbox("Provider", ["All"] + provider_list)
selected_food_type = st.sidebar.selectbox("Food Type", ["All"] + food_type_list)
selected_meal_type = st.sidebar.selectbox("Meal Type", ["All"] + meal_type_list)


# Filtered Data View

st.header("📦 Available Food Listings")

query = """
SELECT f.Food_ID, f.Food_Name, f.Quantity, f.Expiry_Date, 
       p.Name AS Provider_Name, p.City, f.Food_Type, f.Meal_Type, p.Contact
FROM food_listings f
JOIN providers p ON f.Provider_ID = p.Provider_ID
WHERE (? = 'All' OR p.City = ?)
  AND (? = 'All' OR p.Name = ?)
  AND (? = 'All' OR f.Food_Type = ?)
  AND (? = 'All' OR f.Meal_Type = ?)
"""
params = (selected_city, selected_city, selected_provider, selected_provider,
          selected_food_type, selected_food_type, selected_meal_type, selected_meal_type)

df_filtered = run_query(query, params)
st.dataframe(df_filtered)

 
# Contact Details Section
 
st.subheader("Contact Details")

contact_type = st.radio("Show contacts for:", ["Providers", "Receivers"])

if contact_type == "Providers":
    df_contact = run_query("SELECT Name, City, Contact FROM providers")
else:
    df_contact = run_query("SELECT Name, City, Contact FROM receivers")

st.dataframe(df_contact)

 
# Display 15 SQL Queries Outputs

st.header("📊 Analysis Reports")

queries_list = [
    (
        "How many food providers and receivers are there in each city?",
        """
        SELECT City, SUM(total_providers) AS total_providers, SUM(total_receivers) AS total_receivers
        FROM (
            SELECT City, COUNT(*) AS total_providers, 0 AS total_receivers FROM providers GROUP BY City
            UNION ALL
            SELECT City, 0 AS total_providers, COUNT(*) AS total_receivers FROM receivers GROUP BY City
        ) combined
        GROUP BY City
        ORDER BY City;
        """
    ),
    (
        "Which type of food provider contributes the most food?",
        """
        SELECT Type, count(*) as providers_count
        FROM providers
        GROUP BY Type
        ORDER BY providers_count DESC"""
    ),
    (
       "What is the contact information of food providers in a specific city?",
       """
       SELECT City, group_concat(Contact) as contacts
       FROM providers
       GROUP BY City""" 
    ),
    (
        "Which receivers have claimed the most food?",
        """
        SELECT Receiver_ID,
        Name,
        City,
        COUNT(*) as times_received
        FROM receivers
        GROUP BY Receiver_ID
        ORDER BY times_received desc
        LIMIT 5"""
    ),
    (
        "What is the total quantity of food available from all providers?",
        """
        SELECT SUM(Quantity) as total_quantity
        FROM food_listings"""
    ),
    (
        "Which city has the highest number of food listings?",
        """
        SELECT Location, count(*) as times_listed, SUM(Quantity) as total_quantity
        FROM food_listings
        GROUP BY Location
        ORDER BY times_listed DESC , total_quantity DESC
        LIMIT 1"""
    ),
    (
        "What are the most commonly available food types?",
        """
        SELECT Food_Type, COUNT(*) as times_listed
        FROM food_listings
        GROUP BY Food_Type
        ORDER BY times_listed desc"""
    ),
    (
        " How many food claims have been made for each food item?",
        """
        SELECT fl.Food_Name, COUNT(c.Claim_ID) as claims_count
        FROM food_listings fl
        LEFT JOIN Claims c on fl.Food_ID = c.Food_ID
        GROUP BY fl.Food_Name
        ORDER BY claims_count desc"""
    ),
    (
        "Which provider has had the highest number of successful food claims?",
        """
        SELECT fl.Provider_ID, p.Name, p.City, p.Contact, COUNT(c.Claim_ID) as claims_count
        FROM food_listings fl
        LEFT JOIN providers p on fl.Provider_ID = p.Provider_ID
        JOIN claims c on fl.Food_ID = c.Food_ID
        WHERE c.Status = 'Completed'
        GROUP BY fl.Provider_ID, p.Name, p.City, p.Contact
        ORDER BY claims_count desc
        LIMIT 1"""
    ),
    (
        "What percentage of food claims are completed vs. pending vs. canceled?",
        """
        SELECT Status,
        COUNT(*) * 100.0 / (SELECT COUNT(*) FROM Claims) AS percentage_composition
        FROM Claims
        GROUP BY Status;"""
    ),
    (
        "What is the average quantity of food claimed per receiver?",
        """
        SELECT c.Receiver_ID, AVG(fl.Quantity) AS average_quantity_claimed
        FROM Claims c
        JOIN food_listings fl ON c.Food_ID = fl.Food_ID
        GROUP BY c.Receiver_ID;"""
    ),
    (
        "What is the most claimed food type?",
        """
        SELECT fl.Food_Name, COUNT(Claim_ID) as times_claimed, SUM(fl.Quantity) as total_quantity
        FROM food_listings fl
        JOIN claims c on fl.Food_ID = c.Food_ID
        GROUP BY fl.Food_Name
        ORDER BY total_quantity desc, times_claimed desc
        LIMIT 1"""
    ),
    (
        "Which meal type (breakfast, lunch, dinner, snacks) is claimed the most?",
        """
        select fl.Meal_Type, count(c.Claim_ID) as claims_count
        from food_listings fl
        join claims c on fl.Food_ID = c.Food_ID
        group by fl.Meal_Type
        order by claims_count desc
        limit 1"""
    ),
    (
        "What is the total quantity of food donated by each provider?",
        """
        select fl.Provider_ID, p.Name, p.City, sum(fl.Quantity) as total_quantity
        from food_listings fl
        join providers p on fl.Provider_ID = p.Provider_ID
        group by fl.Provider_ID, p.Name, p.City
        order by total_quantity desc"""
    ),
    (
        "Which location has placed most number of claims?",
        """
        select r.City, count(c.claim_ID) as claims_count
from claims c
join receivers r on c.Receiver_ID = r.Receiver_ID
group by r.City
order by claims_count desc
limit 1"""
    )
]

for idx, (question, sql) in enumerate(queries_list, 1):
    st.subheader(f"{idx}. {question}")
    st.code(sql, language="sql")
    st.dataframe(run_query(sql))
