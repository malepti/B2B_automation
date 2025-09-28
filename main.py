"""
Lead Generation & Personalized Outreach Script
----------------------------------------------
Features:
- Fetch leads from Apollo API (or mock fallback if no API key).
- Scrape company websites for insights.
- Extract contact emails.
- Score leads based on insights.
- Generate AI-personalized outreach messages (Gemini API).
- Save enriched leads into CSV.
- Inputs taken directly from keyboard (user prompt).
"""

import os
import re
import csv
import time
import requests
from bs4 import BeautifulSoup
import google.generativeai as genai
from dotenv import load_dotenv

# ---------------- CONFIGURATION ----------------
load_dotenv()

APOLLO_API_KEY = os.getenv("APOLLO_API_KEY")   # Apollo key in .env
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")   # Gemini key in .env
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "models/gemini-2.5-pro")

# ---------------- EMAIL / CONTACT FINDING ----------------
def find_email_on_website(website_url):
    """
    Scrape the given website for email addresses.
    Returns the first found email or None.
    """
    if not website_url or not website_url.startswith("http"):
        return None
    try:
        resp = requests.get(website_url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code != 200:
            return None

        # Find emails
        emails = set(re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", resp.text))

        # Filter common non-contact emails
        filtered = [
            e for e in emails
            if not any(x in e.lower() for x in ["example.com", "noreply", "no-reply",
                                                "support@", "privacy@", "abuse@", "admin@"])
        ]
        if filtered:
            return filtered[0]
        elif emails:
            return list(emails)[0]
        return None
    except Exception:
        return None


# ---------------- LEAD SCORING ----------------
def score_lead(insights):
    """
    Simple scoring:
    +1 for each relevant keyword found in insights,
    +1 per insight (up to 3).
    """
    keywords = ["innovation", "ai", "cloud", "growth", "technology",
                "hardware", "infrastructure", "expansion", "automation", "digital"]
    score = 0
    for insight in insights:
        for kw in keywords:
            if kw in insight.lower():
                score += 1
    score += min(len(insights), 3)
    return score


# ---------------- APOLLO LEAD GENERATION ----------------
def get_leads_from_apollo(criteria, max_leads=10):
    """
    Get leads using Apollo API.
    Falls back to mock data if API key is not set or request fails.
    """
    if not APOLLO_API_KEY:
        return [{"name": f"Company{i}",
                 "website": f"https://www.example{i}.com",
                 "employee_count": 50 + i * 10} for i in range(1, max_leads + 1)]

    url = "https://api.apollo.io/v1/organizations/search"
    headers = {
        "Cache-Control": "no-cache",
        "Content-Type": "application/json",
        "X-Api-Key": APOLLO_API_KEY,
    }
    payload = {
        "q_organization_num_employees_ranges": [criteria.get("company_size", "51-100")],
        "q_organization_industry_tags": [criteria.get("industry", "Information Technology")],
        "q_organization_locations": [criteria.get("location", "United States")],
        "page": 1,
        "per_page": max_leads,
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        orgs = data.get("organizations", [])
        return [{
            "name": org.get("name"),
            "website": org.get("website_url") or org.get("domain"),
            "employee_count": org.get("estimated_num_employees") or org.get("num_employees"),
        } for org in orgs][:max_leads]
    except Exception as e:
        print(f"[Apollo API Error] {e}")
        return [{"name": f"Company{i}",
                 "website": f"https://www.example{i}.com",
                 "employee_count": 50 + i * 10} for i in range(1, max_leads + 1)]


# ---------------- WEBSITE SCRAPING ----------------
def scrape_company_website(url):
    """
    Scrape homepage for 2-3 key points (headline, about, first paragraph).
    """
    try:
        resp = requests.get(url, timeout=8)
        soup = BeautifulSoup(resp.text, "html.parser")
        points = []
        if (h1 := soup.find("h1")) and h1.text.strip():
            points.append(h1.text.strip())
        if (about := soup.find(string=lambda t: t and "about" in t.lower())):
            points.append(about.strip())
        if (p := soup.find("p")) and p.text.strip():
            points.append(p.text.strip())
        return list(dict.fromkeys(points))[:3]
    except Exception as e:
        return [f"Could not scrape: {e}"]


# ---------------- GEMINI AI MESSAGE GENERATION ----------------
def generate_personalized_message(company, insights):
    """
    Use Gemini API to generate personalized outreach message.
    Falls back to a template if API key not available.
    """
    if not GEMINI_API_KEY:
        return f"Hi {company['name']}, we provide hardware solutions for businesses like yours. Let's connect!"

    genai.configure(api_key=GEMINI_API_KEY)
    prompt = f"""
    You are a B2B sales rep for a computer hardware store.
    Write a professional, personalized outreach message to {company['name']}
    (website: {company['website']}, {company['employee_count']} employees).
    Reference these company insights: {insights}.
    Highlight how your hardware solutions can help their business.
    Keep it concise and relevant.
    """
    try:
        model = genai.GenerativeModel(GEMINI_MODEL)
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"[AI Error] Hi {company['name']}, we provide hardware solutions. ({e})"


# ---------------- CSV UTILS ----------------
def clean_field(val, maxlen=300):
    if val is None:
        return ""
    if isinstance(val, list):
        s = "; ".join(str(x).replace("\n", " ").strip() for x in val)
    else:
        s = str(val).replace("\n", " ").strip()
    s = " ".join(s.split())
    if len(s) > maxlen:
        s = s[:maxlen] + "..."
    return s


# ---------------- MAIN PIPELINE ----------------
def main():
    print("\n--- Lead Generation & Outreach ---\n")
    company_size = input("Enter company size (e.g., 50-200): ") or "100-1000"
    industry = input("Enter industry type (e.g., software): ") or "technology"
    location = input("Enter location (e.g., United States): ") or "United States"

    print("\nSearching for leads...")
    leads = get_leads_from_apollo(
        criteria={"company_size": company_size, "industry": industry, "location": location},
        max_leads=8,
    )

    # Deduplicate
    seen, deduped = set(), []
    for company in leads:
        key = (company.get("name", "").lower(), (company.get("website") or "").lower())
        if key in seen:
            continue
        seen.add(key)
        deduped.append(company)

    enriched_leads = []
    for company in deduped:
        print(f"\nProcessing {company['name']} ({company['website']})...")
        insights = scrape_company_website(company["website"])
        lead_score = score_lead(insights)
        email = find_email_on_website(company["website"])
        message = generate_personalized_message(company, insights)

        print("  Insights:", insights)
        print("  Lead Score:", lead_score)
        print("  Contact Email:", email)
        print("  Message:", message)

        enriched_leads.append({
            "name": company["name"],
            "website": company["website"],
            "employee_count": company["employee_count"],
            "insights": insights,
            "message": message,
            "score": lead_score,
            "email": email,
        })
        time.sleep(1)  # politeness

    # Save results
    with open("leads_output.csv", "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "website", "employee_count", "insights", "message", "score", "email"])
        writer.writeheader()
        for lead in enriched_leads:
            try:
                writer.writerow({
                    "name": clean_field(lead["name"], 100),
                    "website": clean_field(lead["website"], 100),
                    "employee_count": clean_field(lead["employee_count"], 20),
                    "insights": clean_field(lead["insights"], 300),
                    "message": clean_field(lead["message"], 300),
                    "score": clean_field(lead["score"], 10),
                    "email": clean_field(lead["email"], 100),
                })
            except Exception:
                continue

    print("\n✅ Results saved to leads_output.csv")


if __name__ == "__main__":
    main()
