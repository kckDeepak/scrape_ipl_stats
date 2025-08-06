from bs4 import BeautifulSoup
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from webdriver_manager.chrome import ChromeDriverManager
import os

def scrape_ipl_stats():
    # Setup the driver
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service)
    url = 'https://www.hindustantimes.com/cricket/ipl/player-stats'

    try:
        # Open the website
        driver.get(url)
        time.sleep(3)  # Initial wait for page load
        driver.maximize_window()

        # Handle cookies popup
        try:
            cookies = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//button[contains(text(), "Accept") or contains(text(), "Allow") or contains(@class, "cookie")]'))
            )
            cookies.click()
            time.sleep(2)
        except:
            print("No cookies button found, continuing...")

        # Scroll multiple times to load all dynamic content
        for _ in range(3):  # Scroll 3 times
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)

        # Click "Show All" buttons for each table
        try:
            show_more_buttons = driver.find_elements(By.XPATH, '//a[contains(text(), "Show All")]')
            for button in show_more_buttons:
                try:
                    driver.execute_script("arguments[0].scrollIntoView(true);", button)
                    button.click()
                    time.sleep(2)  # Wait for table to expand
                except:
                    print("Could not click a Show All button, continuing...")
        except:
            print("No Show All buttons found, continuing...")

        # Parse page with BeautifulSoup
        soup = BeautifulSoup(driver.page_source, 'html.parser')

        # Define stat categories and their table identifiers
        stat_categories = [
            {'name': 'highest_score', 'title': 'Highest Score IPL 2025', 'columns': ['Rank', 'Player', 'HS', 'VS', 'BF', 'SR', 'TS', 'Match date']},
            {'name': 'best_strike_rate', 'title': 'Best Strike Rate IPL 2025', 'columns': ['Rank', 'Player', 'Mat', 'SR', 'Runs', '4s', '6s', 'Avg', 'Inn', '30s', '50s', '100s']},
            {'name': 'most_fifties', 'title': 'Most Fifties IPL 2025', 'columns': ['Rank', 'Player', '50s', 'Mat', 'Avg', 'SR', 'RS', '4s', '6s', 'Inn', '30s', '100s']},
            {'name': 'most_hundreds', 'title': 'More Hundreds IPL 2025', 'columns': ['Rank', 'Player', '100s', 'Mat', 'Avg', 'SR', 'RS', '4s', '6s', 'Inn', '30s', '50s']},
            {'name': 'most_fours', 'title': 'Most 4s IPL 2025', 'columns': ['Rank', 'Player', '4s', 'Mat', '6s', 'Avg', 'SR', 'RS', 'Inn', '30s', '50s', '100s']},
            {'name': 'most_sixes', 'title': 'Most 6s IPL 2025', 'columns': ['Rank', 'Player', '6s', 'Mat', '4s', 'Avg', 'SR', 'RS', 'Inn', '30s', '50s', '100s']},
            {'name': 'best_bowling_strike_rate', 'title': 'Best Bowling Strike Rate IPL 2025', 'columns': ['Rank', 'Player', 'Mat', 'SR', 'BBF', 'Wkts', 'RG', 'OVR', 'EC']},
            {'name': 'most_expensive_bowler', 'title': 'Most Expensive Bowler IPL 2025', 'columns': ['Rank', 'Player', 'Run', 'OVR', 'EC', 'Wkts', 'VS']},
            {'name': 'highest_team_total', 'title': 'Highest Team Total IPL 2025', 'columns': ['Rank', 'Team', 'T-SC', 'VS', 'Date', 'Vnu']},
            {'name': 'lowest_team_total', 'title': 'Lowest Team Total IPL 2025', 'columns': ['Rank', 'Team', 'Score', 'VS', 'Date', 'Venue']},
            {'name': 'most_thirties', 'title': 'Most Thirties IPL 2025', 'columns': ['Rank', 'Player', '30s', 'Mat', 'Avg', 'SR', 'RS', '4s', '6s', 'Inn', '50s', '100s']}
        ]

        output_dir = r'D:\projects\DataScraping\Output'
        os.makedirs(output_dir, exist_ok=True)

        # Process each stat category
        for category in stat_categories:
            try:
                # Find the table by its title
                table = soup.find('h2', string=category['title'])
                if table:
                    table = table.find_next('table')  # Find the next table after the h2
                    if table:
                        # Extract headers dynamically
                        headers = [th.text.strip() for th in table.find('thead').find_all('th') if th.text.strip()]
                        if not headers:
                            headers = category['columns']  # Fallback to predefined columns

                        # Extract rows
                        rows = []
                        for tr in table.find('tbody').find_all('tr'):
                            cells = [td.text.strip() for td in tr.find_all('td')]
                            if cells:
                                # Adjust for rows with fewer or more columns
                                if len(cells) < len(headers):
                                    cells.extend([''] * (len(headers) - len(cells)))
                                elif len(cells) > len(headers):
                                    cells = cells[:len(headers)]  # Truncate extra columns
                                rows.append(cells)

                        # Create DataFrame
                        df = pd.DataFrame(rows, columns=headers)
                        df = df.dropna(how='all')  # Drop empty rows

                        # Save to CSV
                        output_path = os.path.join(output_dir, f'ipl2025_{category["name"]}.csv')
                        df.to_csv(output_path, index=False)
                        print(f"Saved {category['name']} to {output_path}")
                    else:
                        print(f"Table for {category['name']} not found.")
                else:
                    print(f"Section for {category['name']} not found.")
            except Exception as e:
                print(f"Error processing {category['name']}: {str(e)}")

        # Scrape player images and links
        df_link = pd.DataFrame(columns=['Player', 'Image', 'Link'])
        tables = soup.find_all('table')
        names = []
        images = []
        links = []

        for table in tables:
            rows = table.find('tbody').find_all('tr')
            for row in rows:
                first_cell = row.find('td') 
                player_cell = first_cell.find_next('td') if first_cell else None
                if player_cell:
                    name = player_cell.text.strip()
                    link = player_cell.find('a')
                    img = player_cell.find('img')
                    names.append(name)
                    links.append(link['href'] if link else None)
                    images.append(img['src'] if img and 'src' in img.attrs else None)
                    print(f"Found player: {name}, Link: {link['href'] if link else None}, Image: {img['src'] if img else None}")

        df_link = pd.DataFrame({'Player': names, 'Image': images, 'Link': links})
        df_link = df_link.dropna(how='all')  # Drop empty rows
        output_path = os.path.join(output_dir, 'ipl2025_player_links.csv')
        df_link.to_csv(output_path, index=False)
        print(f"Saved player links to {output_path}")

    except Exception as e:
        print(f"An error occurred: {str(e)}")
    finally:
        driver.quit()

if __name__ == "__main__":
    scrape_ipl_stats()