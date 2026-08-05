# EL PAIS Selenium BrowserStack Assignment

Technical assignment demonstrating web scraping, API integration,
text processing, and cross-browser testing using Selenium and BrowserStack.

## Features

- Opens EL PAIS in Spanish
- Scrapes the first 5 articles from the Opinion section
- Extracts article titles and content
- Downloads article cover images when available
- Translates Spanish headlines to English using RapidAPI
- Identifies words repeated more than twice across translated headlines
- Runs cross-browser tests using BrowserStack
- Executes 5 BrowserStack tests in parallel
- Tests desktop and mobile environments

## BrowserStack Environments

- Chrome - Windows 11
- Edge - Windows 11
- Safari - macOS
- Chrome - Android
- Safari - iPhone

## Installation

Create and activate a Python virtual environment, then install:

```bash
pip install -r requirements.txt