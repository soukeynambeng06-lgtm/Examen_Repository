import io
import os
import base64
import sqlite3
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

KOBO_URL = 'https://ee.kobotoolbox.org/x/qWuVShhT'
GOOGLE_FORM_URL = 'https://forms.gle/RKzXju7GWWJKN6FVA'

TEAL_FONCE = '#0b3c49'
TEAL = '#12606f'
AMBRE = '#f2a541'
AMBRE_FONCE = '#e08e1b'

st.set_page_config(page_title = 'MY DATA APP', layout = 'wide')


@st.cache_data(show_spinner = False)
def encoder_image(image_file):
    if not os.path.exists(image_file):
        return None
    from PIL import Image
    img = Image.open(image_file).convert('RGB')
    img.thumbnail((1600, 1600))
    buffer = io.BytesIO()
    img.save(buffer, format = 'JPEG', quality = 70)
    return base64.b64encode(buffer.getvalue()).decode()


def add_bg_from_local(image_file):
    encoded = encoder_image(image_file)
    if encoded is not None:
        st.markdown('<style>.stApp {background-image: url(data:image/jpeg;base64,' + encoded + '); background-size: cover; background-attachment: fixed;}</style>',
                    unsafe_allow_html = True)

add_bg_from_local(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'images', 'background.jpg'))

st.markdown('''<style>
[data-testid="stHeader"] {position: fixed; top: 0; z-index: 999; background-color: ''' + TEAL_FONCE + ''';}
[data-testid="stHeader"] * {color: white; fill: white;}
.block-container {padding-top: 5rem !important;}
[data-testid="stSidebar"] {background-color: ''' + TEAL_FONCE + ''';}
[data-testid="stSidebar"] * {color: white;}
[data-testid="stSidebar"] [data-baseweb="select"] > div {background-color: ''' + TEAL + '''; border: 1px solid ''' + AMBRE + ''';}
.stApp p, .stApp li, .stApp label, .stApp h2, .stApp h3, .stApp span {color: white;}
.stApp a {color: ''' + AMBRE + ''';}
.stButton>button, .stDownloadButton>button, .stLinkButton>a {font-size: 13px; height: 3em; width: 25em;
    background-color: ''' + AMBRE + '''; border: 0; border-radius: 6px;}
.stButton>button p, .stDownloadButton>button p, .stLinkButton>a p {color: ''' + TEAL_FONCE + '''; font-weight: 600;}
.stButton>button:hover, .stDownloadButton>button:hover, .stLinkButton>a:hover {background-color: ''' + AMBRE_FONCE + ''';}
div.stButton, div.stDownloadButton {display: flex; justify-content: center;}
[data-testid="stAlert"] {background-color: rgba(11, 60, 73, 0.9); border-radius: 8px;}
[data-testid="stAlert"] * {color: white;}
</style>''', unsafe_allow_html = True)

st.markdown("<h1 style='text-align: center; color: white;'>MY DATA APP</h1>", unsafe_allow_html = True)

st.markdown("""
Cette application permet de scraper des données sur Books to Scrape, Gaaraas et Dakar-Auto sur plusieurs pages en utilisant exclusivement Selenium. Elle permet aussi de consulter et télécharger les données déjà enregistrées, sans refaire le scraping.
* **Bibliothèques Python :** base64, pandas, streamlit, selenium, matplotlib, sqlite3
* **Sources des données :** [Books to Scrape](https://books.toscrape.com/) - [Gaaraas](https://www.gaaraas.com/fr/users/dakar-auto) - [Dakar-Auto](https://dakar-auto.com/senegal/motos-and-scooters-3) - Bulletins météo ANACIM.
""")


def lancer_driver():
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    options = Options()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--blink-settings=imagesEnabled=false')
    options.add_experimental_option('prefs', {'profile.managed_default_content_settings.images': 2})
    options.page_load_strategy = 'eager'
    if os.path.exists('/usr/bin/chromium'):
        options.binary_location = '/usr/bin/chromium'
        return webdriver.Chrome(service = Service('/usr/bin/chromedriver'), options = options)
    return webdriver.Chrome(options = options)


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
                cellules = driver.find_elements(By.CSS_SELECTOR, 'table.table-striped td')
                dic = {
                    'titre': driver.find_element(By.CSS_SELECTOR, 'h1').text,
                    'prix': driver.find_element(By.CSS_SELECTOR, 'p.price_color').text,
                    'disponibilite': driver.find_element(By.CSS_SELECTOR, 'p.availability').text,
                    'nb_produits': nb_produits,
                    'note': driver.find_element(By.CSS_SELECTOR, 'p.star-rating').get_attribute('class').split()[-1],
                    'reviews': cellules[6].text,
                    'description': ' '.join([e.text for e in driver.find_elements(By.CSS_SELECTOR, '#product_description + p')]),
                    'categorie': driver.find_elements(By.CSS_SELECTOR, 'ul.breadcrumb li a')[-1].text,
                    'taxe': cellules[4].text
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


def scrape_selenium(fonction, nb_pages):
    driver = None
    try:
        with st.spinner('Scraping en cours...'):
            driver = lancer_driver()
            return fonction(driver, nb_pages)
    except Exception as e:
        st.error(f"Le scraping Selenium a rencontré une erreur : {e}")
        return pd.DataFrame()
    finally:
        if driver is not None:
            driver.quit()


def trouver_base():
    dossier_app = os.path.dirname(os.path.abspath(__file__))
    chemins = [
        os.path.join(dossier_app, "data", "Projet.db"),
        os.path.join(dossier_app, "Projet.db"),
    ]
    for chemin in chemins:
        if os.path.isfile(chemin):
            return chemin
    return chemins[0]


DB_PATH = trouver_base()


@st.cache_data(show_spinner = False)
def lire_table(table):
    if not os.path.isfile(DB_PATH):
        st.error(f"Base de données introuvable : {DB_PATH}")
        return None

    conn = sqlite3.connect(DB_PATH)
    try:
        tables = pd.read_sql_query(
            "SELECT name FROM sqlite_master WHERE type='table'", conn
        )["name"].tolist()

        if table not in tables:
            return None

        return pd.read_sql_query(f'SELECT * FROM "{table}"', conn)
    except Exception as e:
        st.error(f"Erreur lors de la lecture de {table} : {e}")
        return None
    finally:
        conn.close()


@st.cache_data(show_spinner = False)
def lire_excel(chemin):
    return pd.read_excel(chemin)


def convertir_prix(df):
    if 'prix' in df.columns:
        df['prix'] = pd.to_numeric(
            df['prix'].astype(str).str.replace(r'[^0-9.]', '', regex = True),
            errors = 'coerce'
        )
    return df


@st.cache_data(show_spinner = False)
def preparer_dashboard():
    books = lire_table('Books_table')
    gaaraas = lire_table('Gaaraas_table')
    motos = lire_table('Motos_table')
    meteo = lire_table('Meteo_table')
    if books is None or gaaraas is None or motos is None or meteo is None:
        return None
    books, gaaraas, motos = convertir_prix(books), convertir_prix(gaaraas), convertir_prix(motos)
    meteo['periode'] = meteo['annee'].astype(str) + '-' + meteo['mois'].astype(str).str.zfill(2)
    return books, gaaraas, motos, meteo


def load_(dataframe, title, key, telechargement = True) :
    if st.button(title, key):
        st.subheader('Dimension des données')
        st.write('Dimension des données : ' + str(dataframe.shape[0]) + ' lignes et ' + str(dataframe.shape[1]) + ' colonnes.')
        st.dataframe(dataframe)
        if telechargement:
            st.download_button('Télécharger les données en CSV', dataframe.to_csv(index = False).encode('utf-8'),
                               file_name = title.replace(' ', '_') + '.csv', mime = 'text/csv',
                               key = 'csv' + key, on_click = 'ignore')


def graphique(titre, serie, couleur, kind = 'bar'):
    serie.index = [' '.join(str(i).split()) for i in serie.index]
    fig, ax = plt.subplots(figsize = (6, 4))
    serie.plot(kind = kind, ax = ax, color = couleur)
    ax.set_title(titre, fontsize = 10)
    ax.set_xlabel('')
    plt.xticks(rotation = 45, ha = 'right', fontsize = 8)
    plt.tight_layout()
    return fig


def afficher(colonne, fig):
    colonne.pyplot(fig)
    plt.close(fig)


st.sidebar.header('Paramètres')
Pages_indexes = list(range(1, 101))
Pages = st.sidebar.selectbox('Nombre de pages à scraper', Pages_indexes)
Choices = st.sidebar.selectbox('Options', ['Scraper les données', 'Télécharger les données',
                                           'Dashboard des données', "Évaluer l'application"])

if Choices == 'Scraper les données':
    st.info("Le scraping est effectué exclusivement avec Selenium.")
    bouton_books = st.button('Données Livres', key = '1')
    bouton_vehicules = st.button('Données Véhicules', key = '2')
    bouton_motos = st.button('Données Motos', key = '3')
    df = None
    if bouton_books:
        df = scrape_selenium(scrape_books_selenium, Pages)
    elif bouton_vehicules:
        df = scrape_selenium(scrape_gaaraas_selenium, Pages)
    elif bouton_motos:
        df = scrape_selenium(scrape_motos_selenium, Pages)
    if df is not None:
        if df.shape[0] == 0:
            st.warning('Aucune donnée récupérée pour cette source.')
        else:
            st.subheader('Dimension des données')
            st.write('Dimension des données : ' + str(df.shape[0]) + ' lignes et ' + str(df.shape[1]) + ' colonnes.')
            st.dataframe(df)
            st.download_button('Télécharger les données en CSV', df.to_csv(index = False).encode('utf-8'),
                               file_name = 'scraped_data.csv', mime = 'text/csv', key = 'csv_scrape', on_click = 'ignore')

elif Choices == 'Télécharger les données':
    fichiers = {'Données Livres': 'data/books_toscrape.xlsx', 'Données Véhicules': 'data/gaaraas.xlsx',
                'Données Motos': 'data/dakar_auto_motos.xlsx'}
    for i, (nom, chemin) in enumerate(fichiers.items()):
        if os.path.exists(chemin):
            if st.button(nom, key = str(i)):
                donnees = lire_excel(chemin)
                st.subheader('Dimension des données')
                st.write('Dimension des données : ' + str(donnees.shape[0]) + ' lignes et ' + str(donnees.shape[1]) + ' colonnes.')
                st.dataframe(donnees)
                st.download_button('Télécharger les données en CSV', donnees.to_csv(index = False).encode('utf-8'),
                                   file_name = nom.replace(' ', '_') + '.csv', mime = 'text/csv',
                                   key = 'csv' + str(i), on_click = 'ignore')
        else:
            st.warning('Fichier introuvable : ' + chemin)
    df_bulletins = lire_table('Meteo_brut_table')
    if df_bulletins is not None:
        load_(df_bulletins, 'Données Bulletins météo brutes', '9')
    else:
        df_meteo = lire_table('Meteo_table')
        if df_meteo is not None:
            load_(df_meteo, 'Données météo', '9')
        else:
            st.warning(f"Aucune table météo trouvée dans {DB_PATH}.")

elif Choices == 'Dashboard des données':
    donnees = preparer_dashboard()
    if donnees is None:
        st.warning(f"Une ou plusieurs tables nettoyées sont absentes de {DB_PATH}. Tables attendues : Books_table, Gaaraas_table, Motos_table et Meteo_table.")
    else:
        books, gaaraas, motos, meteo = donnees
        vert, bleu = AMBRE, '#5fc4d0'
        c1, c2 = st.columns(2)
        afficher(c1, graphique('Top 5 marques de véhicules (Gaaraas)', gaaraas['marque'].value_counts().head(5), vert))
        afficher(c2, graphique('Top 5 localisations des motos (Dakar-Auto)', motos['localisation'].value_counts().head(5), bleu))
        c3, c4 = st.columns(2)
        afficher(c3, graphique('Prix moyen des véhicules par année', gaaraas.groupby('annee')['prix'].mean(), vert, 'line'))
        afficher(c4, graphique('Prix moyen des motos par type', motos.groupby('type')['prix'].mean().sort_values(ascending = False).head(8), bleu))
        c5, c6 = st.columns(2)
        afficher(c5, graphique('Nombre de livres par note (Books to Scrape)', books['note'].value_counts().sort_index(), vert))
        afficher(c6, graphique('Prix moyen des livres par catégorie (10 plus chères)', books.groupby('categorie')['prix'].mean().sort_values(ascending = False).head(10), bleu))
        c7, c8 = st.columns(2)
        afficher(c7, graphique('Températures maximales moyennes par mois', meteo.groupby('periode')['tmax_maxmax'].mean(), vert, 'line'))
        afficher(c8, graphique('Température maximale moyenne par station', meteo.groupby('station')['tmax_maxmax'].mean().sort_values(ascending = False), bleu))

        load_(gaaraas, 'Données Véhicules (nettoyées)', '11', False)
        load_(motos, 'Données Motos (nettoyées)', '12', False)
        load_(books, 'Données Livres (nettoyées)', '13', False)
        load_(meteo.drop(columns = ['periode']), 'Données Météo (nettoyées)', '14', False)

else:
    st.markdown("<h2 style='text-align: center; color: white;'>Donnez votre avis</h2>", unsafe_allow_html = True)
    c1, c2 = st.columns(2)
    c1.link_button('Formulaire d\'évaluation Kobo', KOBO_URL, use_container_width = True)
    c2.link_button('Évaluation Google Forms', GOOGLE_FORM_URL, use_container_width = True)
