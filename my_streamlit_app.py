import os
import base64
import sqlite3
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from requests import get                 # récupérer le contenu de la page
from bs4 import BeautifulSoup as bs      # s'assurer que le contenu est dans un objet beautifulsoup

# Liens des deux formulaires d'évaluation
KOBO_URL = 'https://ee.kobotoolbox.org/x/qWuVShhT'
GOOGLE_FORM_URL = 'https://forms.gle/RKzXju7GWWJKN6FVA'

HEADERS = {'User-Agent': 'Mozilla/5.0'}

st.set_page_config(page_title = 'MY DATA APP', layout = 'wide')


# Image de fond (base64)
def add_bg_from_local(image_file):
    if os.path.exists(image_file):
        with open(image_file, 'rb') as f:
            encoded = base64.b64encode(f.read()).decode()
        st.markdown('<style>.stApp {background-image: url(data:image/jpeg;base64,' + encoded + '); background-size: cover;}</style>',
                    unsafe_allow_html = True)

add_bg_from_local('images/background.jpg')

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
Cette application permet de scraper des données sur Books to Scrape, Gaaraas et Dakar-Auto sur plusieurs pages, avec BeautifulSoup ou Selenium. Elle permet aussi de télécharger directement les données déjà scrapées, sans refaire le scraping.
* **Bibliothèques Python :** base64, pandas, streamlit, requests, bs4, selenium, matplotlib, sqlite3
* **Sources des données :** [Books to Scrape](https://books.toscrape.com/) - [Gaaraas](https://www.gaaraas.com/fr/users/dakar-auto) - [Dakar-Auto](https://dakar-auto.com/senegal/motos-and-scooters-3) - Bulletins météo ANACIM.
""")


# ---------- Fonctions de scraping (BeautifulSoup, comme en cours) ----------
def scrape_books(nb_pages):
    df = pd.DataFrame()
    for index_page in range(1, nb_pages + 1):
        url = f'https://books.toscrape.com/catalogue/page-{index_page}.html'
        page_source = get(url, headers = HEADERS)
        soup_page = bs(page_source.content, 'html.parser')
        containers = soup_page.find_all('li', 'col-xs-6 col-sm-4 col-md-3 col-lg-3')
        if len(containers) == 0:
            break
        data = []
        for container in containers:
            try:
                dic = {
                    'titre': container.h3.a['title'],
                    'prix': container.find('p', 'price_color').text,
                    'disponibilite': container.find('p', 'instock availability').text.strip(),
                    'note': container.find('p', 'star-rating')['class'][1]
                }
                data.append(dic)
            except:
                pass
        DF = pd.DataFrame(data)
        df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
    return df


def scrape_gaaraas(nb_pages):
    df = pd.DataFrame()
    for index_page in range(1, nb_pages + 1):
        url = f'https://www.gaaraas.com/fr/users/dakar-auto?page={index_page}'
        page_source = get(url, headers = HEADERS)
        soup_page = bs(page_source.content, 'html.parser')
        containers = soup_page.find_all('a', 'common-ad-card')
        if len(containers) == 0:
            break
        data = []
        for container in containers:
            try:
                titre = container.find('h4').text.strip()
                dic = {
                    'marque': titre.split()[1],
                    'modele': ' '.join(titre.split()[2:]),
                    'annee': titre.split()[0],
                    'prix': container.find('span', 'price-wrap').text.strip(),
                    'kilometrage': container.find('div', 'ad-vehicle-mileage').text.strip(),
                    'boite_vitesses': container.find('div', 'transmission').text.strip(),
                    'region': container.find('div', 'location').text.strip()
                }
                data.append(dic)
            except:
                pass
        DF = pd.DataFrame(data)
        df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
    return df


def scrape_motos(nb_pages):
    df = pd.DataFrame()
    for index_page in range(1, nb_pages + 1):
        url = f'https://dakar-auto.com/senegal/motos-and-scooters-3?page={index_page}'
        page_source = get(url, headers = HEADERS)
        soup_page = bs(page_source.content, 'html.parser')
        containers = soup_page.find_all('div', 'listing-card')
        if len(containers) == 0:
            break
        data = []
        for container in containers:
            try:
                dic = {
                    'marque': container.find('h2', 'listing-card__header__title').text.strip(),
                    'type': container.find('h4', 'listing-card__header__category').text.strip(),
                    'prix': container.find('h3', 'listing-card__header__price').text.strip(),
                    'localisation': container.find('div', 'entry-zone-address').text.strip(),
                    'attributs': ' | '.join([li.text.strip() for li in container.find_all('li', 'listing-card__attribute')]),
                    'date': container.find('p', 'time').text.strip(),
                    'proprietaire': container.find('p', 'time-author').text.strip()
                }
                data.append(dic)
            except:
                pass
        DF = pd.DataFrame(data)
        df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
    return df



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


def scrape_gaaraas_selenium(driver, nb_pages):
    from selenium.webdriver.common.by import By
    df = pd.DataFrame()
    for index_page in range(1, nb_pages + 1):
        driver.get(f'https://www.gaaraas.com/fr/users/dakar-auto?page={index_page}')
        containers = driver.find_elements(By.CSS_SELECTOR, 'a.common-ad-card')
        if len(containers) == 0:
            break
        data = []
        for container in containers:
            try:
                titre = container.find_element(By.CSS_SELECTOR, 'h4').text
                dic = {
                    'marque': titre.split()[1],
                    'modele': ' '.join(titre.split()[2:]),
                    'annee': titre.split()[0],
                    'prix': container.find_element(By.CSS_SELECTOR, 'span.price-wrap').text,
                    'kilometrage': container.find_element(By.CSS_SELECTOR, 'div.ad-vehicle-mileage').text,
                    'boite_vitesses': container.find_element(By.CSS_SELECTOR, 'div.transmission').text,
                    'region': container.find_element(By.CSS_SELECTOR, 'div.location').text
                }
                data.append(dic)
            except:
                pass
        DF = pd.DataFrame(data)
        df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
    return df


def scrape_motos_selenium(driver, nb_pages):
    from selenium.webdriver.common.by import By
    df = pd.DataFrame()
    for index_page in range(1, nb_pages + 1):
        driver.get(f'https://dakar-auto.com/senegal/motos-and-scooters-3?page={index_page}')
        containers = driver.find_elements(By.CSS_SELECTOR, 'div.listing-card')
        if len(containers) == 0:
            break
        data = []
        for container in containers:
            try:
                dic = {
                    'marque': container.find_element(By.CSS_SELECTOR, 'h2.listing-card__header__title').text,
                    'type': container.find_element(By.CSS_SELECTOR, 'h4.listing-card__header__category').text,
                    'prix': container.find_element(By.CSS_SELECTOR, 'h3.listing-card__header__price').text,
                    'localisation': container.find_element(By.CSS_SELECTOR, 'div.entry-zone-address').text,
                    'attributs': ' | '.join(e.text for e in container.find_elements(By.CSS_SELECTOR, 'li.listing-card__attribute')),
                    'date': container.find_element(By.CSS_SELECTOR, 'p.time').text,
                    'proprietaire': container.find_element(By.CSS_SELECTOR, 'p.time-author').text
                }
                data.append(dic)
            except:
                pass
        DF = pd.DataFrame(data)
        df = pd.concat([df, DF], axis = 0).reset_index(drop = True)
    return df


# Lancer une fonction Selenium (le navigateur est toujours fermé à la fin)
def scrape_selenium(fonction, nb_pages):
    driver = None
    try:
        driver = lancer_driver()
        return fonction(driver, nb_pages)
    except:
        return pd.DataFrame()
    finally:
        if driver is not None:
            driver.quit()


# Scraping sécurisé : si le site est inaccessible, on retourne un tableau vide au lieu de planter
def securise(fonction, nb_pages):
    try:
        return fonction(nb_pages)
    except:
        return pd.DataFrame()


# Lire une table de la base SQL (None si la base ou la table n'existe pas)
def lire_table(table):
    if not os.path.exists('data/Projet.db'):
        return None
    conn = sqlite3.connect('data/Projet.db')
    try:
        df = pd.read_sql_query('SELECT * FROM ' + table, conn)
    except:
        df = None
    conn.close()
    return df


# Fonction de loading des données (affichage + téléchargement en csv)
def load_(dataframe, title, key, telechargement = True) :
    if st.button(title, key):
        st.subheader('Dimension des données')
        st.write('Dimension des données : ' + str(dataframe.shape[0]) + ' lignes et ' + str(dataframe.shape[1]) + ' colonnes.')
        st.dataframe(dataframe)
        if telechargement:
            st.download_button('Télécharger les données en CSV', dataframe.to_csv(index = False).encode('utf-8'),
                               file_name = title.replace(' ', '_') + '.csv', mime = 'text/csv',
                               key = 'csv' + key, on_click = 'ignore')


# Fonction pour les graphiques (matplotlib)
def graphique(titre, serie, couleur, kind = 'bar'):
    serie.index = [' '.join(str(i).split()) for i in serie.index]      # enlève retours à la ligne et tabulations
    fig, ax = plt.subplots(figsize = (6, 4))
    serie.plot(kind = kind, ax = ax, color = couleur)
    ax.set_title(titre, fontsize = 10)
    ax.set_xlabel('')
    plt.xticks(rotation = 45, ha = 'right', fontsize = 8)
    plt.tight_layout()
    return fig


# ---------- Barre latérale : User Input Features ----------
st.sidebar.header('Paramètres')
Pages_indexes = list(range(1, 101))
Pages = st.sidebar.selectbox('Nombre de pages à scraper', Pages_indexes)
Choices = st.sidebar.selectbox('Options', ['Scraper les données', 'Télécharger les données',
                                           'Dashboard des données', "Évaluer l'application"])

# 1. Scraper les données sur plusieurs pages
if Choices == 'Scraper les données':
    Methode = st.sidebar.selectbox('Méthode de scraping', ['BeautifulSoup', 'Selenium'])
    bouton_books = st.button('Données Livres', key = '1')
    bouton_vehicules = st.button('Données Véhicules', key = '2')
    bouton_motos = st.button('Données Motos', key = '3')
    df = None
    if bouton_books:
        df = securise(scrape_books, Pages) if Methode == 'BeautifulSoup' else scrape_selenium(scrape_books_selenium, Pages)
    elif bouton_vehicules:
        df = securise(scrape_gaaraas, Pages) if Methode == 'BeautifulSoup' else scrape_selenium(scrape_gaaraas_selenium, Pages)
    elif bouton_motos:
        df = securise(scrape_motos, Pages) if Methode == 'BeautifulSoup' else scrape_selenium(scrape_motos_selenium, Pages)
    if df is not None:
        if df.shape[0] == 0:
            st.warning('Aucune donnée récupérée pour cette source.')
        else:
            st.subheader('Dimension des données')
            st.write('Dimension des données : ' + str(df.shape[0]) + ' lignes et ' + str(df.shape[1]) + ' colonnes.')
            st.dataframe(df)
            st.download_button('Télécharger les données en CSV', df.to_csv(index = False).encode('utf-8'),
                               file_name = 'scraped_data.csv', mime = 'text/csv', key = 'csv_scrape', on_click = 'ignore')

# 2. Télécharger les données brutes (Web Scraper, non nettoyées)
elif Choices == 'Télécharger les données':
    fichiers = {'Données Livres': 'data/books_toscrape.xlsx', 'Données Véhicules': 'data/gaaraas.xlsx',
                'Données Motos': 'data/dakar_auto_motos.xlsx'}
    for i, (nom, chemin) in enumerate(fichiers.items()):
        if os.path.exists(chemin):
            load_(pd.read_excel(chemin), nom, str(i))
        else:
            st.warning('Fichier introuvable : ' + chemin)
    df_bulletins = lire_table('Meteo_brut_table')
    if df_bulletins is not None:
        load_(df_bulletins, 'Données Bulletins météo', '9')
    else:
        st.warning('Table Meteo_brut_table introuvable dans data/Projet.db')

# 3. Dashboard des données nettoyées (Selenium, base SQL)
elif Choices == 'Dashboard des données':
    books = lire_table('Books_table')
    gaaraas = lire_table('Gaaraas_table')
    motos = lire_table('Motos_table')
    meteo = lire_table('Meteo_table')
    if books is None or gaaraas is None or motos is None or meteo is None:
        st.warning('Tables nettoyées introuvables : vérifie que data/Projet.db est bien dans le dépôt.')
    else:
        vert, bleu = '#7c9a76', '#a9c7ea'
        c1, c2 = st.columns(2)
        c1.pyplot(graphique('Top 5 marques de véhicules (Gaaraas)', gaaraas['marque'].value_counts().head(5), vert))
        c2.pyplot(graphique('Top 5 localisations des motos (Dakar-Auto)', motos['localisation'].value_counts().head(5), bleu))
        c3, c4 = st.columns(2)
        c3.pyplot(graphique('Prix moyen des véhicules par année', gaaraas.groupby('annee')['prix'].mean(), vert, 'line'))
        c4.pyplot(graphique('Prix moyen des motos par type', motos.groupby('type')['prix'].mean().sort_values(ascending = False).head(8), bleu))
        c5, c6 = st.columns(2)
        c5.pyplot(graphique('Nombre de livres par note (Books to Scrape)', books['note'].value_counts().sort_index(), vert))
        c6.pyplot(graphique('Prix moyen des livres par catégorie (10 plus chères)', books.groupby('categorie')['prix'].mean().sort_values(ascending = False).head(10), bleu))
        meteo['periode'] = meteo['annee'].astype(str) + '-' + meteo['mois'].astype(str).str.zfill(2)
        c7, c8 = st.columns(2)
        c7.pyplot(graphique('Températures maximales moyennes par mois', meteo.groupby('periode')['tmax_maxmax'].mean(), vert, 'line'))
        c8.pyplot(graphique('Température maximale moyenne par station', meteo.groupby('station')['tmax_maxmax'].mean().sort_values(ascending = False), bleu))

        load_(gaaraas, 'Données Véhicules (nettoyées)', '11', False)
        load_(motos, 'Données Motos (nettoyées)', '12', False)
        load_(books, 'Données Livres (nettoyées)', '13', False)
        load_(meteo.drop(columns = ['periode']), 'Données Météo (nettoyées)', '14', False)

# 4. Évaluer l'application
else:
    st.markdown("<h2 style='text-align: center; color: white;'>Donnez votre avis</h2>", unsafe_allow_html = True)
    c1, c2 = st.columns(2)
    c1.link_button('Formulaire d\'évaluation Kobo', KOBO_URL, use_container_width = True)
    c2.link_button('Évaluation Google Forms', GOOGLE_FORM_URL, use_container_width = True)
