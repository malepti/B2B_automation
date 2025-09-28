# Lead Generation & Personalized Outreach Automation

## Overview
This project automates B2B lead generation, enrichment, and outreach messaging.  
It integrates Apollo API for company data, scrapes websites for insights, extracts contact emails,  
scores leads, and uses Google's Gemini AI to generate personalized outreach messages.  
Results are saved to a CSV file for further business use.

## Features
- Fetch leads from Apollo API (mock fallback included)
- Scrape company websites for insights (headline, about, first paragraph)
- Extract valid contact emails from websites
- Score leads based on relevant business keywords
- Generate AI-personalized outreach messages (Gemini API)
- Save enriched results to CSV
- User input for company size, industry, and location

## Workflow
1. User enters company size, industry type, and location.
2. Apollo API is queried (or mock data used) to fetch leads.
3. Each lead's website is scraped for insights.
4. Contact emails are extracted using regex filtering.
5. Lead scoring is applied based on insights and keywords.
6. Gemini AI generates a personalized outreach message.
7. Results are written to `leads_output.csv`.

## Configuration
Environment variables must be set in a `.env` file:
```
APOLLO_API_KEY=your_apollo_key
GEMINI_API_KEY=your_gemini_key
GEMINI_MODEL=models/gemini-2.5-pro
```

## Code Structure
- Email/Contact Finding
- Lead Scoring
- Apollo Lead Generation
- Website Scraping
- Gemini AI Message Generation
- CSV Utils
- Main Pipeline

## Execution
Run the script:
```bash
python main.py
```
You will be prompted for company size, industry, and location.  
Results will be displayed in the console and saved to `leads_output.csv`.

## Business Context
This script supports realistic B2B workflows by identifying potential clients, enriching their profiles,  
and generating personalized outreach messaging. It demonstrates API integration, web scraping,  
and AI-assisted communication in a clean, maintainable Python codebase.
