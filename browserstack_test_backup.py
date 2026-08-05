import os
import re
from collections import Counter

import requests
from dotenv import load_dotenv

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException
)


# =========================================================
# CONFIGURATION
# =========================================================

load_dotenv()

BROWSERSTACK_USERNAME = os.getenv(
    "BROWSERSTACK_USERNAME"
)

BROWSERSTACK_ACCESS_KEY = os.getenv(
    "BROWSERSTACK_ACCESS_KEY"
)

RAPIDAPI_KEY = os.getenv(
    "RAPIDAPI_KEY"
)

OPINION_URL = "https://elpais.com/opinion/"

NUMBER_OF_ARTICLES = 5

WAIT_TIME = 20

IMAGE_FOLDER = "downloaded_images"


# =========================================================
# VALIDATE ENVIRONMENT VARIABLES
# =========================================================

if not BROWSERSTACK_USERNAME:
    raise ValueError(
        "BROWSERSTACK_USERNAME not found in .env"
    )

if not BROWSERSTACK_ACCESS_KEY:
    raise ValueError(
        "BROWSERSTACK_ACCESS_KEY not found in .env"
    )

if not RAPIDAPI_KEY:
    raise ValueError(
        "RAPIDAPI_KEY not found in .env"
    )


# =========================================================
# BROWSERSTACK URL
# =========================================================

BROWSERSTACK_URL = (
    "https://"
    + BROWSERSTACK_USERNAME
    + ":"
    + BROWSERSTACK_ACCESS_KEY
    + "@hub-cloud.browserstack.com/wd/hub"
)


# =========================================================
# CREATE BROWSERSTACK DRIVER
# =========================================================

def create_browserstack_driver():

    options = webdriver.ChromeOptions()

    options.set_capability(
        "browserName",
        "Chrome"
    )

    options.set_capability(
        "browserVersion",
        "latest"
    )

    bstack_options = {
        "os": "Windows",
        "osVersion": "11",

        "projectName":
            "EL PAIS Selenium Assignment",

        "buildName":
            "Complete Assignment Test",

        "sessionName":
            "Chrome Windows Full Workflow"
    }

    options.set_capability(
        "bstack:options",
        bstack_options
    )

    driver = webdriver.Remote(
        command_executor=BROWSERSTACK_URL,
        options=options
    )

    return driver


# =========================================================
# CHECK IF EL PAIS BLOCKED ACCESS
# =========================================================

def check_access_restriction(driver):

    body = driver.find_element(
        By.TAG_NAME,
        "body"
    ).text.lower()

    blocked_messages = [
        "access is temporarily restricted",
        "unusual activity from your device or network"
    ]

    for message in blocked_messages:

        if message in body:

            raise RuntimeError(
                "EL PAIS temporarily restricted "
                "this BrowserStack session."
            )


# =========================================================
# VERIFY SPANISH
# =========================================================

def verify_spanish(driver):

    html = WebDriverWait(
        driver,
        WAIT_TIME
    ).until(
        EC.presence_of_element_located(
            (By.TAG_NAME, "html")
        )
    )

    language = html.get_attribute("lang")

    print(
        f"Detected language: {language}"
    )

    if not language:

        raise AssertionError(
            "HTML language attribute not found."
        )

    if not language.lower().startswith("es"):

        raise AssertionError(
            f"Expected Spanish, found {language}"
        )

    print(
        "PASS: Website is displayed in Spanish."
    )


# =========================================================
# GET FIRST FIVE OPINION ARTICLES
# =========================================================

def get_article_links(driver):

    print("\nFinding Opinion articles...")

    WebDriverWait(
        driver,
        WAIT_TIME
    ).until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "article")
        )
    )

    article_elements = driver.find_elements(
        By.CSS_SELECTOR,
        "article"
    )

    print(
        f"Article elements found: "
        f"{len(article_elements)}"
    )

    article_links = []

    for article in article_elements:

        selectors = [
            "h2 a",
            "h3 a",
            "header a"
        ]

        for selector in selectors:

            try:

                links = article.find_elements(
                    By.CSS_SELECTOR,
                    selector
                )

                for link in links:

                    url = link.get_attribute(
                        "href"
                    )

                    if (
                        url
                        and "elpais.com" in url
                        and "/opinion/" in url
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
            f"Expected 5 Opinion articles, "
            f"found {len(article_links)}."
        )

    article_links = article_links[
        :NUMBER_OF_ARTICLES
    ]

    print(
        f"PASS: Found {len(article_links)} "
        "Opinion articles."
    )

    for index, url in enumerate(
        article_links,
        start=1
    ):

        print(
            f"{index}. {url}"
        )

    return article_links


# =========================================================
# EXTRACT TITLE
# =========================================================

def extract_title(driver):

    selectors = [
        "article h1",
        "main h1",
        "h1"
    ]

    for selector in selectors:

        try:

            elements = driver.find_elements(
                By.CSS_SELECTOR,
                selector
            )

            for element in elements:

                title = element.text.strip()

                if title:
                    return title

        except Exception:
            continue

    # Fallback to Open Graph title
    try:

        element = driver.find_element(
            By.CSS_SELECTOR,
            'meta[property="og:title"]'
        )

        title = element.get_attribute(
            "content"
        )

        if title:
            return title.strip()

    except NoSuchElementException:
        pass

    raise AssertionError(
        "Could not extract article title."
    )


# =========================================================
# EXTRACT ARTICLE CONTENT
# =========================================================

def extract_content(driver):

    selectors = [
        "article p",
        "main article p",
        "main p"
    ]

    for selector in selectors:

        elements = driver.find_elements(
            By.CSS_SELECTOR,
            selector
        )

        paragraphs = []

        for element in elements:

            text = element.text.strip()

            if text and len(text) > 20:
                paragraphs.append(text)

        # Remove duplicate paragraphs
        paragraphs = list(
            dict.fromkeys(paragraphs)
        )

        if paragraphs:

            return "\n\n".join(
                paragraphs
            )

    return ""


# =========================================================
# GET IMAGE URL
# =========================================================

def get_cover_image(driver):

    try:

        image = driver.find_element(
            By.CSS_SELECTOR,
            'meta[property="og:image"]'
        )

        return image.get_attribute(
            "content"
        )

    except NoSuchElementException:

        return None


# =========================================================
# DOWNLOAD IMAGE
# =========================================================

def download_image(
    image_url,
    article_number
):

    if not image_url:

        print(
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
                "Mozilla/5.0"
        }

        response = requests.get(
            image_url,
            headers=headers,
            timeout=30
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
            f"article_{article_number}"
            f"{extension}"
        )

        with open(
            filename,
            "wb"
        ) as file:

            file.write(
                response.content
            )

        print(
            f"Image saved: {filename}"
        )

        return filename

    except requests.RequestException as error:

        print(
            f"Image download failed: {error}"
        )

        return None


# =========================================================
# TRANSLATE SPANISH → ENGLISH
# =========================================================

def translate_to_english(
    spanish_text
):

    url = (
        "https://rapid-translate-multi-traduction."
        "p.rapidapi.com/t"
    )

    payload = {
        "from": "es",
        "to": "en",
        "q": [
            spanish_text
        ]
    }

    headers = {
        "Content-Type":
            "application/json",

        "X-RapidAPI-Key":
            RAPIDAPI_KEY,

        "X-RapidAPI-Host":
            "rapid-translate-multi-traduction."
            "p.rapidapi.com"
    }

    response = requests.post(
        url,
        json=payload,
        headers=headers,
        timeout=30
    )

    if response.status_code != 200:

        raise RuntimeError(
            "Translation API failed. "
            f"Status: {response.status_code}. "
            f"Response: {response.text}"
        )

    result = response.json()

    if (
        not isinstance(result, list)
        or not result
    ):

        raise RuntimeError(
            "Unexpected translation "
            f"response: {result}"
        )

    return result[0]


# =========================================================
# SCRAPE ONE ARTICLE
# =========================================================

def scrape_article(
    driver,
    article_url,
    article_number
):

    print("\n" + "=" * 75)

    print(
        f"ARTICLE {article_number}"
    )

    print("=" * 75)

    driver.get(
        article_url
    )

    WebDriverWait(
        driver,
        WAIT_TIME
    ).until(
        EC.presence_of_element_located(
            (By.TAG_NAME, "body")
        )
    )

    check_access_restriction(
        driver
    )

    print(
        f"Loaded URL: "
        f"{driver.current_url}"
    )

    # Get title
    title_spanish = extract_title(
        driver
    )

    # Get article body
    content_spanish = extract_content(
        driver
    )

    # Get image
    image_url = get_cover_image(
        driver
    )

    print("\nSPANISH TITLE:")

    print(
        title_spanish
    )

    print("\nSPANISH CONTENT:")

    if content_spanish:

        print(
            content_spanish
        )

    else:

        print(
            "No article content extracted."
        )

    print("\nCOVER IMAGE:")

    image_path = download_image(
        image_url,
        article_number
    )

    return {
        "url":
            article_url,

        "title_spanish":
            title_spanish,

        "content_spanish":
            content_spanish,

        "image_url":
            image_url,

        "image_path":
            image_path
    }


# =========================================================
# TRANSLATE ALL HEADLINES
# =========================================================

def translate_headlines(
    articles
):

    print("\n" + "=" * 75)

    print(
        "TRANSLATED HEADLINES"
    )

    print("=" * 75)

    translated_titles = []

    for index, article in enumerate(
        articles,
        start=1
    ):

        english_title = (
            translate_to_english(
                article[
                    "title_spanish"
                ]
            )
        )

        article[
            "title_english"
        ] = english_title

        translated_titles.append(
            english_title
        )

        print(
            f"\nARTICLE {index}"
        )

        print(
            "Spanish:"
        )

        print(
            article[
                "title_spanish"
            ]
        )

        print(
            "English:"
        )

        print(
            english_title
        )

    return translated_titles


# =========================================================
# REPEATED WORD ANALYSIS
# =========================================================

def analyze_repeated_words(
    translated_titles
):

    print("\n" + "=" * 75)

    print(
        "REPEATED WORD ANALYSIS"
    )

    print("=" * 75)

    combined_text = " ".join(
        translated_titles
    ).lower()

    words = re.findall(
        r"\b[a-zA-Z]+(?:'[a-zA-Z]+)?\b",
        combined_text
    )

    counts = Counter(
        words
    )

    repeated_words = {
        word: count
        for word, count
        in counts.items()
        if count > 2
    }

    repeated_words = dict(
        sorted(
            repeated_words.items(),
            key=lambda item:
                (-item[1], item[0])
        )
    )

    if repeated_words:

        print(
            "\nWords repeated more "
            "than twice:"
        )

        for word, count in (
            repeated_words.items()
        ):

            print(
                f"{word}: {count}"
            )

    else:

        print(
            "\nNo words occurred "
            "more than twice."
        )

    return repeated_words


# =========================================================
# COMPLETE ASSIGNMENT
# =========================================================

def run_assignment():

    driver = None

    try:

        print("=" * 75)

        print(
            "EL PAIS + BROWSERSTACK "
            "TECHNICAL ASSIGNMENT"
        )

        print("=" * 75)

        # ---------------------------------------------
        # CONNECT TO BROWSERSTACK
        # ---------------------------------------------

        print(
            "\nConnecting to BrowserStack..."
        )

        driver = (
            create_browserstack_driver()
        )

        print(
            "PASS: Connected to BrowserStack."
        )

        # ---------------------------------------------
        # OPEN EL PAIS OPINION
        # ---------------------------------------------

        print(
            "\nOpening EL PAIS Opinion..."
        )

        driver.get(
            OPINION_URL
        )

        WebDriverWait(
            driver,
            WAIT_TIME
        ).until(
            EC.presence_of_element_located(
                (By.TAG_NAME, "body")
            )
        )

        check_access_restriction(
            driver
        )

        print(
            "PASS: EL PAIS Opinion loaded."
        )

        # ---------------------------------------------
        # VERIFY SPANISH
        # ---------------------------------------------

        verify_spanish(
            driver
        )

        # ---------------------------------------------
        # GET FIRST FIVE ARTICLES
        # ---------------------------------------------

        article_links = (
            get_article_links(
                driver
            )
        )

        # ---------------------------------------------
        # SCRAPE FIVE ARTICLES
        # ---------------------------------------------

        articles = []

        for index, url in enumerate(
            article_links,
            start=1
        ):

            article = scrape_article(
                driver,
                url,
                index
            )

            articles.append(
                article
            )

        if len(articles) != 5:

            raise AssertionError(
                "Exactly five articles "
                "were not processed."
            )

        print("\n" + "=" * 75)

        print(
            "PASS: 5 ARTICLES SCRAPED"
        )

        print("=" * 75)

        # ---------------------------------------------
        # TRANSLATE TITLES
        # ---------------------------------------------

        translated_titles = (
            translate_headlines(
                articles
            )
        )

        # ---------------------------------------------
        # REPEATED WORDS
        # ---------------------------------------------

        analyze_repeated_words(
            translated_titles
        )

        # ---------------------------------------------
        # COMPLETE
        # ---------------------------------------------

        print("\n" + "=" * 75)

        print(
            "ASSIGNMENT WORKFLOW "
            "COMPLETED SUCCESSFULLY"
        )

        print("=" * 75)

    except Exception as error:

        print("\n" + "=" * 75)

        print(
            "TEST FAILED"
        )

        print("=" * 75)

        print(
            f"{type(error).__name__}: "
            f"{error}"
        )

        raise

    finally:

        if driver is not None:

            driver.quit()

            print(
                "\nBrowserStack session closed."
            )


# =========================================================
# START PROGRAM
# =========================================================

if __name__ == "__main__":

    run_assignment()