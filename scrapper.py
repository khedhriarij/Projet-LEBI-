import time
import csv
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, TimeoutException


class HelloWorkScraper:
    def __init__(self):
        service = Service(executable_path=r"C:\SeleniumDrivers\chromedriver.exe")
        self.driver = webdriver.Chrome(service=service)
        self.wait = WebDriverWait(self.driver, 10)
        self.offers_data = []

    def setup_csv(self):
        """Créer le fichier CSV avec les en-têtes"""
        filename = f"hellowork_offers_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        headers = [
            "page",
            "id_offre",
            "titre",
            "entreprise",
            "localisation",
            "type_contrat",
            "salaire",
            "date_publication",
            "url_offre",
            "temps_travail",
            "teletravail",
            "super_recruteur",
            "description"
        ]

        with open(filename, 'w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file, delimiter=';')
            writer.writerow(headers)

        return filename

    def append_to_csv(self, filename, data):
        """Ajouter une ligne au CSV"""
        with open(filename, 'a', newline='', encoding='utf-8') as file:
            writer = csv.writer(file, delimiter=';')
            writer.writerow(data)

    def safe_extract(self, element, selector, attribute=None, default=""):
        """Méthode générique pour extraire du texte avec gestion des erreurs"""
        try:
            elem = element.find_element(By.CSS_SELECTOR, selector)
            if attribute:
                return elem.get_attribute(attribute).strip()
            return elem.text.strip()
        except:
            return default

    def extract_entreprise(self, carte):
        """Extraire le nom de l'entreprise séparé du titre"""
        try:
            entreprise_elem = carte.find_element(By.CSS_SELECTOR, '[data-cy="offerTitle"] p.tw-typo-s')
            return entreprise_elem.text.strip()
        except:
            try:
                h3 = carte.find_element(By.CSS_SELECTOR, '[data-cy="offerTitle"] h3')
                p_elements = h3.find_elements(By.TAG_NAME, 'p')
                if len(p_elements) > 1:
                    return p_elements[1].text.strip()
            except:
                pass
        return ""  # Chaîne vide au lieu de "Non spécifié"

    def extract_date_publication(self, carte):
        """Extraire la date de publication"""
        try:
            date_elem = carte.find_element(By.CSS_SELECTOR, '.tw-text-grey-500')
            return date_elem.text.strip()
        except:
            return ""  # Chaîne vide au lieu de "Non spécifié"

    def extract_temps_travail(self, carte):
        """Extraire le type de temps de travail"""
        try:
            tags = carte.find_elements(By.CSS_SELECTOR, '.tw-readonly.tw-tag-secondary-s')
            for tag in tags:
                text = tag.text.strip()
                if "Temps" in text:
                    return text
        except:
            pass
        return ""  # Chaîne vide au lieu de "Temps plein"

    def extract_teletravail(self, carte):
        """Extraire l'information sur le télétravail"""
        try:
            teletravail_tags = carte.find_elements(By.CSS_SELECTOR, '[data-cy="contractTag"]')
            for tag in teletravail_tags:
                if "télétravail" in tag.text.lower() or "teletravail" in tag.text.lower():
                    return tag.text.strip()
        except:
            pass
        return ""  # Chaîne vide au lieu de "Non"

    def extract_super_recruteur(self, carte):
        """Vérifier si c'est un super recruteur"""
        try:
            carte.find_element(By.CSS_SELECTOR, '[data-cy="superRecruiterBadge"]')
            return "Oui"
        except:
            return ""  # Chaîne vide au lieu de "Non"

    def extract_description_from_detail(self, url):
        """Extraire la description depuis la page détaillée"""
        try:
            original_window = self.driver.current_window_handle
            self.driver.execute_script("window.open('');")
            self.driver.switch_to.window(self.driver.window_handles[1])

            self.driver.get("https://www.hellowork.com" + url)
            time.sleep(2)

            description = ""
            selectors = [
                '.tw-prose',
                '[data-cy="offerDescription"]',
                '.offer-description',
                '.job-description'
            ]

            for selector in selectors:
                try:
                    desc_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    description = desc_elem.text[:500] + "..."
                    break
                except:
                    continue

            self.driver.close()
            self.driver.switch_to.window(original_window)

            return description
        except Exception as e:
            print(f"Erreur extraction description: {e}")
            return ""  # Chaîne vide en cas d'erreur

    def extract_offer_data(self, carte, filename, current_page):
        """Extraire toutes les données d'une offre"""
        try:
            # ID de l'offre
            id_offre = self.safe_extract(carte, '[data-id-storage-item-id]', 'data-id-storage-item-id')
            if not id_offre:
                id_offre = self.safe_extract(carte, '[data-offer-id]', 'data-offer-id')

            # Titre
            titre = self.safe_extract(carte, '[data-cy="offerTitle"]')

            # Séparer titre et entreprise
            entreprise = self.extract_entreprise(carte)

            # Si l'entreprise est dans le titre, la retirer
            if entreprise and entreprise in titre:
                titre = titre.replace(entreprise, "").strip()

            # Localisation
            localisation = self.safe_extract(carte, '[data-cy="localisationCard"]')
            if not localisation:
                localisation = self.safe_extract(carte, '.tw-text-grey-500')

            # Type de contrat
            contrat = self.safe_extract(carte, '[data-cy="contractCard"]')

            # Salaire
            salaire = self.safe_extract(carte, ".tw-typo-s-bold")
            if not salaire:
                salaire = self.safe_extract(carte, '[data-cy="salaryCard"]')

            # Date de publication
            date_pub = self.extract_date_publication(carte)

            # URL de l'offre
            url_offre = self.safe_extract(carte, '[data-cy="offerTitle"] a', 'href')
            if url_offre and not url_offre.startswith("http"):
                url_offre = "https://www.hellowork.com" + url_offre

            # Temps de travail
            temps_travail = self.extract_temps_travail(carte)

            # Télétravail
            teletravail = self.extract_teletravail(carte)

            # Super recruteur
            super_recruteur = self.extract_super_recruteur(carte)

            # Description (optionnel)
            description = ""
            # Uncomment pour extraire la description complète
            # if url_offre and url_offre != "https://www.hellowork.com":
            #     description = self.extract_description_from_detail(url_offre)

            # Préparer les données pour CSV
            data_row = [
                current_page,
                id_offre,
                titre,
                entreprise,
                localisation,
                contrat,
                salaire,
                date_pub,
                url_offre,
                temps_travail,
                teletravail,
                super_recruteur,
                description
            ]

            # Ajouter au CSV
            self.append_to_csv(filename, data_row)

            # Ajouter à la liste en mémoire
            self.offers_data.append({
                'page': current_page,
                'id': id_offre,
                'titre': titre,
                'entreprise': entreprise,
                'localisation': localisation,
                'contrat': contrat,
                'salaire': salaire,
                'date': date_pub,
                'url': url_offre,
                'temps_travail': temps_travail,
                'teletravail': teletravail,
                'super_recruteur': super_recruteur,
                'description': description
            })

            return True

        except Exception as e:
            print(f"Erreur extraction offre: {e}")
            # Enregistrer une ligne avec des champs vides pour maintenir la cohérence
            empty_row = [current_page] + [""] * 12
            self.append_to_csv(filename, empty_row)
            return False

    def scrape_page(self, filename, page_number):
        """Scraper une page spécifique via son numéro"""
        print(f"\n{'=' * 60}")
        print(f"Page {page_number}")
        print(f"{'=' * 60}")

        try:
            # Construire l'URL SANS mot-clé spécifique pour toutes les offres
            url = f"https://www.hellowork.com/fr-fr/emploi/recherche.html?p={page_number}"
            print(f"Chargement: {url}")
            self.driver.get(url)
            time.sleep(3)

            # Vérifier si la page est vide
            try:
                empty_selectors = [
                    '.tw-text-center',
                    '[data-cy="noResultMessage"]',
                    '.no-results',
                    '.empty-state'
                ]

                for selector in empty_selectors:
                    try:
                        empty_message = self.driver.find_element(By.CSS_SELECTOR, selector)
                        if any(term in empty_message.text.lower() for term in
                               ["aucune offre", "0 résultat", "pas d'offre", "no result"]):
                            print(f"Page {page_number} vide, arrêt du scraping.")
                            return False
                    except:
                        continue
            except:
                pass

            # Attendre la liste des offres
            liste_offres = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'ul[aria-label="liste des offres"]'))
            )

            # Extraire toutes les cartes d'offre
            cartes_offres = liste_offres.find_elements(By.CSS_SELECTOR, "li > div[data-id-storage-target='item']")

            # Si pas de résultats avec ce sélecteur, essayer d'autres sélecteurs
            if not cartes_offres:
                alternative_selectors = [
                    '[data-cy="jobCard"]',
                    '.job-card',
                    '.offer-card',
                    '.tw-bg-white'
                ]

                for selector in alternative_selectors:
                    cartes_offres = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if cartes_offres:
                        break

            if not cartes_offres:
                print(f"Aucune offre trouvée sur la page {page_number}")
                return False

            print(f"Nombre d'offres trouvées: {len(cartes_offres)}")

            # Extraire chaque offre
            succes_count = 0
            for i, carte in enumerate(cartes_offres, 1):
                print(f"  Extraction offre {i}/{len(cartes_offres)}...")
                if self.extract_offer_data(carte, filename, page_number):
                    succes_count += 1

            print(f"  {succes_count}/{len(cartes_offres)} offres extraites avec succès")

            return True

        except TimeoutException:
            print(f"Timeout sur la page {page_number} - peut-être la fin des résultats")
            return False
        except Exception as e:
            print(f"Erreur sur la page {page_number}: {e}")
            return False

    def run_scraping(self):
        """Exécuter le scraping avec pagination URL-based (400 pages minimum)"""
        print("=" * 60)
        print("DEMARRAGE DU SCRAPING HELLOWORK")
        print("=" * 60)
        print("PRINCIPE APPLIQUE:")
        print("- Pagination URL-based avec paramètre p=")
        print("- Boucle for explicite sur les pages 1 à 400")
        print("- Extraction de TOUTES les offres (pas de filtre)")
        print("- Méthode stable et reproductible")
        print("=" * 60)

        # Paramètres fixes - 400 pages minimum comme imposé
        START_PAGE = 1
        END_PAGE = 400

        print(f"\nConfiguration imposée:")
        print(f"- Pages à scraper: {START_PAGE} à {END_PAGE}")
        print(f"- Filtre: Aucun (toutes les offres)")
        print(f"- Format URL: https://www.hellowork.com/fr-fr/emploi/recherche.html?p=[numero_page]")
        print("=" * 60)

        # Créer le fichier CSV
        filename = self.setup_csv()
        print(f"\nFichier CSV créé: {filename}")
        print("NOTE: Les champs vides seront enregistrés comme chaînes vides")
        print("=" * 60)

        pages_scraped = 0
        offers_scraped = 0
        empty_pages_count = 0

        # BOUCLE FOR POUR LA PAGINATION - 400 PAGES MINIMUM
        for page_num in range(START_PAGE, END_PAGE + 1):
            print(f"\nTraitement de la page {page_num}/{END_PAGE}...")

            # Scraper la page actuelle
            if self.scrape_page(filename, page_num):
                pages_scraped += 1
                offers_scraped = len(self.offers_data)
                empty_pages_count = 0  # Réinitialiser le compteur de pages vides
            else:
                empty_pages_count += 1
                print(f"Page {page_num} vide ou erreur ({empty_pages_count}/5)")

                # Si 5 pages consécutives sont vides, on arrête
                if empty_pages_count >= 5:
                    print(f"\nArrêt prématuré: {empty_pages_count} pages consécutives vides")
                    print(f"   Dernière page valide: {page_num - empty_pages_count}")
                    break

            # Sauvegarder périodiquement
            if pages_scraped % 10 == 0:
                print(f"\nProgression: {pages_scraped} pages, {offers_scraped} offres")
                print(f"   Dernière page traitée: {page_num}")

                # Pause légère pour éviter le blocage
                if pages_scraped % 50 == 0:
                    print(f"   Pause de 5 secondes...")
                    time.sleep(5)

            # Pause courte entre chaque page
            time.sleep(1)

        # Résumé final
        print(f"\n{'=' * 60}")
        print("SCRAPING TERMINÉ")
        print(f"{'=' * 60}")
        print("STATISTIQUES FINALES:")
        print(f"- Pages demandées: {END_PAGE}")
        print(f"- Pages effectivement scrapées: {pages_scraped}")
        print(f"- Offres extraites au total: {len(self.offers_data)}")
        print(f"- Première page: {START_PAGE}")
        print(f"- Dernière page traitée: {START_PAGE + pages_scraped - 1}")
        print(f"- Fichier de sortie: {filename}")

        if pages_scraped < END_PAGE:
            print(f"\nATTENTION: Seulement {pages_scraped} pages scrapées sur {END_PAGE} demandées")
            print("   Raison probable: Fin des résultats disponibles sur HelloWork")
        else:
            print(f"\nSUCCÈS: {pages_scraped} pages scrapées avec succès")

        print(f"{'=' * 60}")

        # Afficher un échantillon détaillé
        if self.offers_data:
            print("\nÉCHANTILLON DES DONNÉES EXTRAITES (5 premières offres):")
            print("-" * 60)
            sample = self.offers_data[:5]
            for i, offer in enumerate(sample, 1):
                print(f"\nOffre #{i} (Page {offer['page']}):")
                print(f"   ID: '{offer['id']}'")
                print(f"   Titre: '{offer['titre']}'")
                print(f"   Entreprise: '{offer['entreprise']}'")
                print(f"   Localisation: '{offer['localisation']}'")
                print(f"   Contrat: '{offer['contrat']}'")
                print(f"   Salaire: '{offer['salaire']}'")
                print(f"   Date: '{offer['date']}'")
                print(f"   Télétravail: '{offer['teletravail']}'")
                print(f"   Super recruteur: '{offer['super_recruteur']}'")
                print(f"   URL: '{offer['url']}'")
                print("   Note: Les guillemets montrent les chaînes vides")

        print(f"\n{'=' * 60}")
        print("Extraction terminée. Fermeture du navigateur...")
        print(f"{'=' * 60}")

        self.driver.quit()

        return filename, len(self.offers_data)


# Point d'entrée unique - exécution obligatoire de 400 pages
if __name__ == "__main__":
    print("=" * 60)
    print("SCRAPER HELLOWORK - VERSION PROFESSIONNELLE")
    print("=" * 60)
    print("CONFIGURATION IMPOSÉE:")
    print("- Extraction de 400 pages minimum")
    print("- Pagination URL-based (paramètre p=)")
    print("- Boucle for explicite de 1 à 400")
    print("- Recherche: TOUTES les offres (pas de filtre)")
    print("- Valeurs manquantes: chaînes vides (pas de 'Non spécifié')")
    print("=" * 60)

    # Compteur de temps
    start_time = datetime.now()
    print(f"\nDémarrage à: {start_time.strftime('%H:%M:%S')}")

    # Demande de confirmation
    confirmation = input("\nCe script va scraper 400 pages minimum. Continuer? (O/N): ")

    if confirmation.upper() == 'O':
        try:
            # Création et exécution du scraper
            scraper = HelloWorkScraper()
            filename, total_offers = scraper.run_scraping()

            # Calcul du temps écoulé
            end_time = datetime.now()
            duration = end_time - start_time

            print(f"\nDurée totale: {duration}")
            print(f"Résumé final: {total_offers} offres extraites")
            print(f"Fichier sauvegardé: {filename}")
            print("\nScript terminé avec succès!")

        except KeyboardInterrupt:
            print(f"\nScript interrompu par l'utilisateur")
            print(f"Durée: {datetime.now() - start_time}")

        except Exception as e:
            print(f"\nERREUR CRITIQUE: {e}")
            print(f"Durée: {datetime.now() - start_time}")

    else:
        print("\nExtraction annulée par l'utilisateur")

    print("=" * 60)