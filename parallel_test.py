import os
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC



load_dotenv()

BROWSERSTACK_USERNAME = os.getenv("BROWSERSTACK_USERNAME")
BROWSERSTACK_ACCESS_KEY = os.getenv("BROWSERSTACK_ACCESS_KEY")

OPINION_URL = "https://elpais.com/opinion/"
WAIT_TIME = 30


if not BROWSERSTACK_USERNAME:
    raise ValueError(
        "BROWSERSTACK_USERNAME was not found in the .env file."
    )

if not BROWSERSTACK_ACCESS_KEY:
    raise ValueError(
        "BROWSERSTACK_ACCESS_KEY was not found in the .env file."
    )


BROWSERSTACK_URL = (
    f"https://{BROWSERSTACK_USERNAME}:"
    f"{BROWSERSTACK_ACCESS_KEY}"
    "@hub-cloud.browserstack.com/wd/hub"
)


BROWSERS = [

    {
        "name": "Chrome Windows 11",
        "browserName": "Chrome",
        "browserVersion": "latest",
        "os": "Windows",
        "osVersion": "11",
        "mobile": False,
    },

    
    {
        "name": "Edge Windows 11",
        "browserName": "Edge",
        "browserVersion": "latest",
        "os": "Windows",
        "osVersion": "11",
        "mobile": False,
    },

    
    {
        "name": "Safari macOS",
        "browserName": "Safari",
        "browserVersion": "latest",
        "os": "OS X",
        "osVersion": "Sequoia",
        "mobile": False,
    },

    
    {
        "name": "Android Chrome",
        "browserName": "android",
        "deviceName": "Samsung Galaxy S23",
        "osVersion": "13.0",
        "realMobile": "true",
        "mobile": True,
    },

    
    {
        "name": "iPhone Safari",
        "browserName": "iPhone",
        "deviceName": "iPhone 15",
        "osVersion": "17",
        "realMobile": "true",
        "mobile": True,
    },
]



def set_browserstack_status(driver, status, reason):
    """
    Marks the BrowserStack session as passed or failed.
    """

    if not driver:
        return

    try:
        payload = {
            "action": "setSessionStatus",
            "arguments": {
                "status": status,
                "reason": reason,
            },
        }

        driver.execute_script(
            "browserstack_executor: "
            + json.dumps(payload)
        )

    except Exception as status_error:
        print(
            "WARNING: Could not update BrowserStack "
            f"session status: {status_error}"
        )



def create_driver(config):

    browser_name = config["browserName"]

    

    if browser_name.lower() == "firefox":
        options = webdriver.FirefoxOptions()

    elif browser_name.lower() == "edge":
        options = webdriver.EdgeOptions()

    elif browser_name.lower() == "safari":
        options = webdriver.SafariOptions()

    else:
        
        options = webdriver.ChromeOptions()

    options.set_capability(
        "browserName",
        browser_name
    )

    

    bstack_options = {
        "projectName": "EL PAIS Selenium Assignment",
        "buildName": "5 Parallel Browser Test",
        "sessionName": config["name"],
    }

    

    if config["mobile"]:

        bstack_options["deviceName"] = (
            config["deviceName"]
        )

        bstack_options["osVersion"] = (
            config["osVersion"]
        )

        bstack_options["realMobile"] = "true"

    

    else:

        options.set_capability(
            "browserVersion",
            config["browserVersion"]
        )

        bstack_options["os"] = config["os"]

        bstack_options["osVersion"] = (
            config["osVersion"]
        )

    options.set_capability(
        "bstack:options",
        bstack_options
    )

    

    driver = webdriver.Remote(
        command_executor=BROWSERSTACK_URL,
        options=options,
    )

    return driver



def test_browser(config):

    driver = None
    name = config["name"]

    try:

        print()
        print("=" * 70)
        print(f"[{name}] Starting BrowserStack session...")
        print("=" * 70)

        

        driver = create_driver(config)

        print(
            f"[{name}] PASS: Connected to BrowserStack."
        )

       

        print(
            f"[{name}] Opening EL PAIS Opinion..."
        )

        driver.get(OPINION_URL)

        WebDriverWait(
            driver,
            WAIT_TIME
        ).until(
            EC.presence_of_element_located(
                (By.TAG_NAME, "body")
            )
        )

        print(
            f"[{name}] PASS: EL PAIS page loaded."
        )

        

        body_text = driver.find_element(
            By.TAG_NAME,
            "body"
        ).text.lower()

        restriction_messages = [
            "access is temporarily restricted",
            "unusual activity from your device or network",
        ]

        for message in restriction_messages:

            if message in body_text:
                raise RuntimeError(
                    "EL PAIS temporarily restricted "
                    "this BrowserStack session."
                )

        print(
            f"[{name}] PASS: "
            "No EL PAIS restriction detected."
        )

        

        html_element = driver.find_element(
            By.TAG_NAME,
            "html"
        )

        language = html_element.get_attribute(
            "lang"
        )

        print(
            f"[{name}] Detected language: {language}"
        )

        if (
            not language
            or not language.lower().startswith("es")
        ):
            raise AssertionError(
                "Expected EL PAIS to be displayed "
                f"in Spanish, but found: {language}"
            )

        print(
            f"[{name}] PASS: "
            "Website is displayed in Spanish."
        )

        

        WebDriverWait(
            driver,
            WAIT_TIME
        ).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "article")
            )
        )

        articles = driver.find_elements(
            By.CSS_SELECTOR,
            "article"
        )

        article_count = len(articles)

        print(
            f"[{name}] Article elements found: "
            f"{article_count}"
        )

        if article_count < 5:
            raise AssertionError(
                "Expected at least 5 Opinion articles, "
                f"but found only {article_count}."
            )

        

        article_links = []

        for article in articles:

            possible_links = article.find_elements(
                By.CSS_SELECTOR,
                "h2 a, h3 a, header a, a"
            )

            for anchor in possible_links:

                url = anchor.get_attribute("href")

                if not url:
                    continue

                if (
                    "elpais.com" in url
                    and "/opinion/" in url
                    and url not in article_links
                ):

                    article_links.append(url)
                    break

            if len(article_links) >= 5:
                break

        

        if len(article_links) < 5:

            raise AssertionError(
                "Expected 5 Opinion article links, "
                f"but found {len(article_links)}."
            )

        print(
            f"[{name}] PASS: "
            "Found first 5 Opinion article links."
        )

        

        for index, url in enumerate(
            article_links[:5],
            start=1
        ):

            print(
                f"[{name}] Article {index}: {url}"
            )

       

        set_browserstack_status(
            driver,
            "passed",
            (
                "EL PAIS Opinion page loaded successfully, "
                "Spanish language verified and first "
                "5 Opinion articles were found."
            ),
        )

        print()
        print(
            f"[{name}] PASS"
        )

        return {
            "browser": name,
            "status": "PASS",
            "articles": article_count,
        }

   

    except Exception as error:

        error_message = (
            f"{type(error).__name__}: {str(error)}"
        )

        print()
        print(
            f"[{name}] FAILED: {error_message}"
        )

       

        if driver:

            set_browserstack_status(
                driver,
                "failed",
                error_message,
            )

        return {
            "browser": name,
            "status": "FAILED",
            "error": error_message,
        }

   

    finally:

        if driver:

            try:
                driver.quit()

                print(
                    f"[{name}] Session closed."
                )

            except Exception as quit_error:

                print(
                    f"[{name}] Warning while closing "
                    f"session: {quit_error}"
                )




def run_parallel_tests():

    print()
    print("=" * 75)
    print(
        "BROWSERSTACK - 5 PARALLEL CROSS-BROWSER TESTS"
    )
    print("=" * 75)

    print()
    print(
        "Starting 5 BrowserStack sessions in parallel..."
    )
    print()

    results = []

   

    with ThreadPoolExecutor(
        max_workers=5
    ) as executor:

        future_to_browser = {
            executor.submit(
                test_browser,
                config
            ): config

            for config in BROWSERS
        }

        

        for future in as_completed(
            future_to_browser
        ):

            config = future_to_browser[
                future
            ]

            try:

                result = future.result()

                results.append(
                    result
                )

            except Exception as error:

                results.append(
                    {
                        "browser":
                            config["name"],

                        "status":
                            "FAILED",

                        "error":
                            (
                                f"{type(error).__name__}: "
                                f"{str(error)}"
                            ),
                    }
                )

    

    print()
    print()
    print("=" * 75)
    print(
        "FINAL CROSS-BROWSER RESULTS"
    )
    print("=" * 75)

    passed = 0

    
    result_map = {
        result["browser"]: result
        for result in results
    }

    for config in BROWSERS:

        browser_name = config["name"]

        result = result_map.get(
            browser_name,
            {
                "browser": browser_name,
                "status": "FAILED",
                "error": "No result returned.",
            }
        )

        status = result["status"]

        print(
            f"{browser_name:<25} : {status}"
        )

        if status == "PASS":

            passed += 1

        elif "error" in result:

            print(
                f"   Error: {result['error']}"
            )

    failed = len(BROWSERS) - passed

    print("-" * 75)

    print(
        f"Passed: {passed}/{len(BROWSERS)}"
    )

    print(
        f"Failed: {failed}/{len(BROWSERS)}"
    )

    print("=" * 75)

    if passed == len(BROWSERS):

        print()
        print(
            "PASS: All 5 BrowserStack tests "
            "completed successfully."
        )

    else:

        print()
        print(
            "FAILED: One or more BrowserStack "
            "tests did not complete successfully."
        )





if __name__ == "__main__":

    run_parallel_tests()