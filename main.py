import os
import re
import time
from collections import Counter
from urllib.parse import urlparse

import requests

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException




OPINION_URL = "https://elpais.com/opinion/"
IMAGE_FOLDER = "downloaded_images"
NUMBER_OF_ARTICLES = 5
WAIT_TIME = 15




def create_driver():
    options = webdriver.ChromeOptions()

    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")

    driver = webdriver.Chrome(options=options)

    return driver




def handle_cookie_popup(driver):
    """
    EL PAIS may display a cookie/consent dialog depending
    on browser and geographic location.

    Failure to find the popup should not fail the test.
    """

    possible_xpaths = [
        "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', "
        "'abcdefghijklmnopqrstuvwxyz'), 'aceptar')]",
        "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', "
        "'abcdefghijklmnopqrstuvwxyz'), 'accept')]",
        "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', "
        "'abcdefghijklmnopqrstuvwxyz'), 'agree')]"
    ]

    for xpath in possible_xpaths:
        try:
            button = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )

            button.click()
            print("Cookie/consent popup handled.")
            return

        except Exception:
            continue

    print("No cookie popup found or popup was not blocking the page.")




def verify_spanish(driver):
    html_element = WebDriverWait(driver, WAIT_TIME).until(
        EC.presence_of_element_located((By.TAG_NAME, "html"))
    )

    language = html_element.get_attribute("lang")

    print(f"Detected page language: {language}")

    if not language:
        raise AssertionError(
            "The page does not contain an HTML language attribute."
        )

    if not language.lower().startswith("es"):
        raise AssertionError(
            f"Expected Spanish language, but found: {language}"
        )

    print("PASS: Website is displayed in Spanish.")




def get_article_links(driver):

    print("\nOpening Opinion section...")

    driver.get(OPINION_URL)

    # Wait for the document to finish loading
    try:
        WebDriverWait(driver, WAIT_TIME).until(
            lambda d: d.execute_script(
                "return document.readyState"
            ) == "complete"
        )
    except TimeoutException:
        pass

    handle_cookie_popup(driver)

    

    try:

        WebDriverWait(driver, WAIT_TIME).until(
            lambda d:
                len(
                    d.find_elements(
                        By.CSS_SELECTOR,
                        "article"
                    )
                ) > 0

                or

                "access is temporarily restricted"
                in d.find_element(
                    By.TAG_NAME,
                    "body"
                ).text.lower()

                or

                "unusual activity from your device or network"
                in d.find_element(
                    By.TAG_NAME,
                    "body"
                ).text.lower()
        )

    except TimeoutException:

        raise RuntimeError(
            "EL PAIS Opinion page did not load "
            "articles within the expected time."
        )

   

    body_text = driver.find_element(
        By.TAG_NAME,
        "body"
    ).text.lower()

    if (
        "access is temporarily restricted" in body_text
        or
        "unusual activity from your device or network"
        in body_text
    ):

        raise RuntimeError(
            "\nEL PAIS BLOCKED THE SELENIUM SESSION.\n"
            "The website detected automated activity.\n"
            "This is an EL PAIS access restriction, "
            "not a Selenium selector error."
        )

    

    article_elements = driver.find_elements(
        By.CSS_SELECTOR,
        "article"
    )

    print(
        f"Article elements detected: "
        f"{len(article_elements)}"
    )

    article_links = []

    for article in article_elements:

        selectors = [
            "h2 a",
            "h3 a",
            "header a",
            "a"
        ]

        for selector in selectors:

            try:

                elements = article.find_elements(
                    By.CSS_SELECTOR,
                    selector
                )

                for element in elements:

                    url = element.get_attribute(
                        "href"
                    )

                    if (
                        url
                        and "elpais.com" in url
                        and url not in article_links
                    ):

                        article_links.append(url)

                        break

                if len(article_links) >= NUMBER_OF_ARTICLES:
                    break

            except Exception:
                continue

        if len(article_links) >= NUMBER_OF_ARTICLES:
            break

    

    if len(article_links) < NUMBER_OF_ARTICLES:

        raise AssertionError(
            f"Expected {NUMBER_OF_ARTICLES} articles, "
            f"but found only {len(article_links)}."
        )

    article_links = article_links[
        :NUMBER_OF_ARTICLES
    ]

    print(
        f"PASS: Found {len(article_links)} "
        f"Opinion articles."
    )

    for index, url in enumerate(
        article_links,
        start=1
    ):
        print(f"{index}. {url}")

    return article_links



def extract_title(driver):

    # Wait until the page itself is loaded
    WebDriverWait(driver, WAIT_TIME).until(
        EC.presence_of_element_located(
            (By.TAG_NAME, "body")
        )
    )

    
    body_text = driver.find_element(
        By.TAG_NAME,
        "body"
    ).text.lower()

    blocked_messages = [
        "access is temporarily restricted",
        "unusual activity from your device or network"
    ]

    if any(
        message in body_text
        for message in blocked_messages
    ):
        raise RuntimeError(
            "EL PAIS restricted access while opening "
            "this individual article."
        )

    selectors = [
        (By.CSS_SELECTOR, "article h1"),
        (By.CSS_SELECTOR, "main h1"),
        (By.TAG_NAME, "h1")
    ]

    for by, selector in selectors:

        try:
            elements = driver.find_elements(by, selector)

            for element in elements:

                title = element.text.strip()

                if title:
                    return title

        except Exception:
            continue

   
    try:

        meta_title = driver.find_element(
            By.CSS_SELECTOR,
            'meta[property="og:title"]'
        )

        title = meta_title.get_attribute(
            "content"
        )

        if title and title.strip():
            return title.strip()

    except NoSuchElementException:
        pass

    
    page_title = driver.title.strip()

    if page_title:

        
        page_title = re.sub(
            r"\s*\|\s*EL PAÍS.*$",
            "",
            page_title,
            flags=re.IGNORECASE
        )

        page_title = re.sub(
            r"\s*-\s*EL PAÍS.*$",
            "",
            page_title,
            flags=re.IGNORECASE
        )

        if page_title.strip():
            return page_title.strip()

    raise AssertionError(
        "Could not extract the article title."
    )




def extract_content(driver):

    selectors = [
        "article p",
        "main article p",
        "main p"
    ]

    paragraphs = []

    for selector in selectors:

        elements = driver.find_elements(
            By.CSS_SELECTOR,
            selector
        )

        current_paragraphs = []

        for element in elements:

            text = element.text.strip()

            if text and len(text) > 20:
                current_paragraphs.append(text)

        if current_paragraphs:
            paragraphs = current_paragraphs
            break

    
    paragraphs = list(dict.fromkeys(paragraphs))

    content = "\n\n".join(paragraphs)

    if not content:
        print(
            "WARNING: Article body could not be extracted."
        )

    return content




def get_cover_image(driver):

    try:
        image_meta = driver.find_element(
            By.CSS_SELECTOR,
            'meta[property="og:image"]'
        )

        image_url = image_meta.get_attribute("content")

        return image_url

    except NoSuchElementException:
        return None




def download_image(image_url, article_number):

    if not image_url:
        print(
            f"Article {article_number}: "
            "No cover image available."
        )
        return None

    try:

        os.makedirs(
            IMAGE_FOLDER,
            exist_ok=True
        )

        headers = {
            "User-Agent":
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }

        response = requests.get(
            image_url,
            headers=headers,
            timeout=20
        )

        response.raise_for_status()

        content_type = response.headers.get(
            "Content-Type",
            ""
        ).lower()

        extension = ".jpg"

        if "png" in content_type:
            extension = ".png"

        elif "webp" in content_type:
            extension = ".webp"

        filename = os.path.join(
            IMAGE_FOLDER,
            f"article_{article_number}{extension}"
        )

        with open(filename, "wb") as image_file:
            image_file.write(response.content)

        print(f"Image saved: {filename}")

        return filename

    except requests.RequestException as error:

        print(
            f"Could not download image for "
            f"Article {article_number}: {error}"
        )

        return None




def scrape_article(driver, article_url, article_number):

    print("\n" + "=" * 80)
    print(f"ARTICLE {article_number}")
    print("=" * 80)

   
    driver.get(article_url)

   
    try:
        WebDriverWait(driver, WAIT_TIME).until(
            lambda d: d.execute_script(
                "return document.readyState"
            ) == "complete"
        )
    except TimeoutException:
        print(
            f"WARNING: Article {article_number} "
            "did not reach complete ready state."
        )

    
    WebDriverWait(driver, WAIT_TIME).until(
        EC.presence_of_element_located(
            (By.TAG_NAME, "body")
        )
    )

    
    print(f"Loaded URL: {driver.current_url}")
    print(f"Page title: {driver.title}")

    

    body_text = driver.find_element(
        By.TAG_NAME,
        "body"
    ).text.lower()

    blocked_messages = [
        "access is temporarily restricted",
        "unusual activity from your device or network"
    ]

    if any(
        message in body_text
        for message in blocked_messages
    ):
        raise RuntimeError(
            f"EL PAIS restricted access while opening "
            f"Article {article_number}."
        )

    

    title = extract_title(driver)

    

    content = extract_content(driver)

    

    image_url = get_cover_image(driver)

   
    print("\nSPANISH TITLE:")
    print(title)

    

    print("\nSPANISH CONTENT:")

    if content:
        print(content)
    else:
        print("No article body available.")

   

    print("\nCOVER IMAGE:")

    image_path = download_image(
        image_url,
        article_number
    )

    

    article_data = {
        "url": article_url,
        "title_spanish": title,
        "content_spanish": content,
        "image_url": image_url,
        "image_path": image_path
    }

    return article_data



def analyze_repeated_words(translated_titles):

    print("\n" + "=" * 80)
    print("REPEATED WORD ANALYSIS")
    print("=" * 80)

    combined_text = " ".join(translated_titles).lower()

    
    words = re.findall(
        r"\b[a-zA-Z]+(?:'[a-zA-Z]+)?\b",
        combined_text
    )

    word_counts = Counter(words)

    repeated_words = {
        word: count
        for word, count in word_counts.items()
        if count > 2
    }

    if repeated_words:

        repeated_words = dict(
            sorted(
                repeated_words.items(),
                key=lambda item: (-item[1], item[0])
            )
        )

        print(
            "\nWords occurring more than twice "
            "across all translated headers:"
        )

        for word, count in repeated_words.items():
            print(f"{word}: {count}")

    else:

        print(
            "\nNo word occurred more than twice "
            "across the translated headers."
        )

    return repeated_words




def main():

    driver = None

    try:

        print("=" * 80)
        print("EL PAIS SELENIUM TECHNICAL ASSIGNMENT")
        print("=" * 80)

        driver = create_driver()

        print("\nOpening EL PAIS Opinion...")
        driver.get(OPINION_URL)

        handle_cookie_popup(driver)

        # Requirement 1
        verify_spanish(driver)

        # Requirement 2
        article_links = get_article_links(driver)

        articles = []

        for index, article_url in enumerate(
            article_links,
            start=1
        ):

            article = scrape_article(
                driver,
                article_url,
                index
            )

            articles.append(article)

        print("\n" + "=" * 80)
        print("SCRAPING COMPLETED")
        print("=" * 80)

        print(
            f"\nSuccessfully processed "
            f"{len(articles)} articles."
        )


        return articles

    except Exception as error:

        print("\nTEST FAILED")
        print(f"Reason: {error}")

        raise

    finally:

        if driver is not None:
            driver.quit()

            print("\nBrowser closed.")


if __name__ == "__main__":
    main()