import os
import base64
import sqlite3
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# Liens des deux formulaires d'évaluation
KOBO_URL = 'https://ee.kobotoolbox.org/x/qWuVShhT'
GOOGLE_FORM_URL = 'https://forms.gle/RKzXju7GWWJKN6FVA'


st.set_page_config(page_title = 'MY DATA APP', layout = 'wide')


# Image de fond (base64)
def add_bg_from_local(image_file):
    if os.path.exists(image_file):
        with open(image_file, 'rb') as f:
            encoded = base64.b64encode(f.read()).decode()
        st.markdown('<style>.stApp {background-image: url(data:image/jpeg;base64,' + encoded + '); background-size: cover;}</style>',
                    unsafe_allow_html = True)

add_bg_from_local(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'images', 'background.jpg'))

# définir quelques styles
st.markdown('''<style>
[data-testid="stSidebar"] {background-color: #74b2e6;}
[data-testid="stSidebar"] * {color: white;}
[data-testid="stHeader"] {background-color: rgba(150,150,150,0.85);}
.stApp p, .stApp li, .stApp label, .stApp h2, .stApp h3, .stApp span {color: white;}
.stButton>button, .stDownloadButton>button, .stLinkButton>a {font-size: 12px; height: 3em; width: 25em;
    background-color: #9a9a9a; color: white; border: 0; border-radius: 6px;}
.stButton>button:hover, .stDownloadButton>button:hover, .stLinkButton>a:hover {background-color: #7b7b7b; color: white;}
div.stButton, div.stDownloadButton {display: flex; justify-content: center;}
.stAlert p {color: #1c1c1c;}
</style>''', unsafe_allow_html = True)

st.markdown("<h1 style='text-align: center; color: black;'>MY DATA APP</h1>", unsafe_allow_html = True)

st.markdown("""
Cette application permet de scraper des données sur Books to Scrape, Gaaraas et Dakar-Auto sur plusieurs pages en utilisant exclusivement Selenium. Elle permet aussi de consulter et télécharger les données déjà enregistrées, sans refaire le scraping.
* **Bibliothèques Python :** base64, pandas, streamlit, selenium, matplotlib, sqlite3
* **Sources des données :** [Books to Scrape](https://books.toscrape.com/) - [Gaaraas](https://www.gaaraas.com/fr/users/dakar-auto) - [Dakar-Auto](https://dakar-auto.com/senegal/motos-and-scooters-3) - Bulletins météo ANACIM.
""")


# ---------- Scraping avec Selenium (mêmes sélecteurs que le notebook) ----------
def lancer_driver():
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    if os.path.exists('/usr/bin/chromium'):          # serveur Streamlit Cloud (packages.txt)
        options.binary_location = '/usr/bin/chromium'
        return webdriver.Chrome(service = Service('/usr/bin/chromedriver'), options = options)
    return webdriver.Chrome(options = options)       # en local : Chrome installé sur l'ordinateur


def scrape_books_selenium(driver, nb_pages):
    from selenium.webdriver.common.by import By
    df = pd.DataFrame()
    for index_page in range(1, nb_pages + 1):
        driver.get(f'https://books.toscrape.com/catalogue/page-{index_page}.html')
        containers = driver.find_elements(By.CSS_SELECTOR, 'article.product_pod')
        if len(containers) == 0:
            break
        nb_produits = len(containers)
        liens = [container.find_element(By.CSS_SELECTOR, 'h3 a').get_attribute('href') for container in containers]
        data = []
        for lien in liens:
            try:
                driver.get(lien)
                dic = {
                    'titre': driver.find_element(By.CSS_SELECTOR, 'h1').text,
                    'prix': driver.find_element(By.CSS_SELECTOR, 'p.price_color').text,
                    'disponibilite': driver.find_element(By.CSS_SELECTOR, 'p.availability').text,
                    'nb_produits': nb_produits,
                    'note': driver.find_element(By.CSS_SELECTOR, 'p.star-rating').get_attribute('class').split()[-1],
                    'reviews': driver.find_elements(By.CSS_SELECTOR, 'table.table-striped td')[6].text,
                    'description': ' '.join([e.text for e in driver.find_elements(By.CSS_SELECTOR, '#product_description + p')]),
                    'categorie': driver.find_elements(By.CSS_SELECTOR, 'ul.breadcrumb li a')[-1].text,
                    'taxe': driver.find_elements(By.CSS_SELECTOR, 'table.table-striped td')[4].text
                }
                data.append(dic)
            except:
                pass
        DF = pd.DataFrame(data)
        df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
    return df

