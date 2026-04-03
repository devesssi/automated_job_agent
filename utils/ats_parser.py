def detect_ats(url: str, html_content: str) -> str:
    """
    Detects the ATS platform based on URL pattern or HTML signature.
    Prioritizing Greenhouse and Lever for the MVP.
    """
    url_lower = url.lower()
    html_lower = html_content.lower()
    
    if "greenhouse.io" in url_lower or "greenhouse-template" in html_lower or 'id="greenhouse"' in html_lower:
        return "Greenhouse"
    
    if "lever.co" in url_lower or "jobs.lever.co" in url_lower or 'id="lever"' in html_lower:
        return "Lever"
        
    if "ashbyhq.com" in url_lower or "ashby-application-form" in html_lower:
        return "Ashby"
        
    return "Unknown"

def extract_form_inputs(html_content: str, ats_platform: str):
    """
    Extracts the application form inputs based on the detected ATS.
    Placeholder for actual DOM ripping logic using BeautifulSoup in the next step.
    """
    pass
