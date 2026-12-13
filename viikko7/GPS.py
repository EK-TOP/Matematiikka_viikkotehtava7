#tämä filu on luotu AI:lla ipynb koodin pohjalta, jotta voidaan esittää "köyhän miehen CI/CD" opettajalle
from math import asin, cos, radians, sin, sqrt

import folium
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium


DATA_URL = "https://raw.githubusercontent.com/EK-TOP/Matematiikka_viikkotehtava7/main/viikko7/location/Location.csv"
TIME = "Time (s)"
ACCURACY = "Horizontal Accuracy (m)"
LATITUDE = "Latitude (°)"
LONGITUDE = "Longitude (°)"
VELOCITY = "Velocity (m/s)"


def haversine(lon1, lat1, lon2, lat2):
    """Laske kahden koordinaattipisteen välinen etäisyys kilometreinä."""
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(min(1.0, a)))
    return c * 6371


st.set_page_config(page_title="GPS-mittauksen analyysi", layout="wide")
st.title("GPS-mittauksen analyysi")

try:
    df = pd.read_csv(DATA_URL)
except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError) as error:
    st.error(f"GPS-aineiston lukeminen epäonnistui: {error}")
    st.stop()

required = [TIME, ACCURACY, LATITUDE, LONGITUDE, VELOCITY]
missing = [column for column in required if column not in df.columns]
if missing:
    st.error(f"GPS-aineistosta puuttuu sarakkeita: {', '.join(missing)}")
    st.stop()

route = df[df[ACCURACY].between(0, 5)].reset_index(drop=True).copy()
if len(route) < 2:
    st.error("Tarkkuusrajauksen jälkeen tarvitaan vähintään kaksi mittauspistettä.")
    st.stop()

route["Etäisyys (m)"] = np.zeros(len(route))
for i in range(len(route) - 1):
    lon_1 = route.loc[i, LONGITUDE]
    lon_2 = route.loc[i + 1, LONGITUDE]
    lat_1 = route.loc[i, LATITUDE]
    lat_2 = route.loc[i + 1, LATITUDE]
    route.loc[i + 1, "Etäisyys (m)"] = haversine(lon_1, lat_1, lon_2, lat_2) * 1000

route["Matka (m)"] = route["Etäisyys (m)"].cumsum()
elapsed = route[TIME].iloc[-1] - route[TIME].iloc[0]
if elapsed <= 0:
    st.error("Viimeisen mittausajan on oltava ensimmäistä myöhempi.")
    st.stop()

distance = route["Matka (m)"].iloc[-1]
average_speed = distance / elapsed
st.write(f"Kokonaismatka: {distance:.1f} m")
st.write(f"Aika ensimmäisestä viimeiseen pisteeseen: {elapsed:.1f} s")
st.write(f"Keskinopeus: {average_speed:.2f} m/s ({average_speed * 3.6:.2f} km/h)")
st.caption("Mukana ovat pisteet, joiden vaakasuuntainen tarkkuusarvio on enintään 5 m.")

st.header("Kuljettu matka")
st.line_chart(route, x=TIME, y="Matka (m)", x_label="Aika (s)", y_label="Etäisyys (m)")

st.header("Mitattu nopeus")
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(route[TIME], route[VELOCITY])
ax.set_xlabel("Aika (s)")
ax.set_ylabel("Mitattu nopeus (m/s)")
fig.tight_layout()
st.pyplot(fig)
plt.close(fig)

st.header("Reitti")
coordinates = list(zip(route[LATITUDE], route[LONGITUDE]))
my_map = folium.Map(
    location=[route[LATITUDE].mean(), route[LONGITUDE].mean()],
    zoom_start=15,
    tiles="OpenStreetMap",
)
folium.PolyLine(coordinates, color="blue", weight=3.5, opacity=1).add_to(my_map)
folium.Marker(coordinates[0], tooltip="Alku").add_to(my_map)
folium.Marker(coordinates[-1], tooltip="Loppu").add_to(my_map)
my_map.fit_bounds(coordinates)
st_folium(my_map, height=450, use_container_width=True, returned_objects=[])
