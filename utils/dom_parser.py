import re
from bs4 import BeautifulSoup, Comment
import json

def extract_form_fields_from_dom(html_content: str) -> list:
    """Extracts actual input fields from the raw HTML securely."""
    soup = BeautifulSoup(html_content, 'html.parser')
    fields = []
    
    for tag in soup.find_all(['input', 'textarea', 'select']):
        tag_type = tag.get('type', '')
        if tag_type in ['hidden', 'submit', 'button', 'file']:
            continue
            
        field_id = tag.get('id') or tag.get('name') or ""
        field_class = " ".join(tag.get('class', []))
        
        # --- NOISE FILTER: Ignore Chatbots, Cookie Banners, Search boxes ---
        noise_patterns = ['chatbot', 'chat-widget', 'aiquery', 'cookie', 'search', 'lp-chat', 'feedback']
        is_noise = any(p in field_id.lower() or p in field_class.lower() for p in noise_patterns)
        if is_noise:
            continue
            
        if not field_id:
            continue
            
        label_text = tag.get('placeholder') or tag.get('aria-label') or ""
        
        if tag.get('id'):
            label = soup.find('label', attrs={'for': tag.get('id')})
            if label:
                label_text = label.get_text(separator=' ', strip=True)
                
        if not label_text:
            parent_label = tag.find_parent('label')
            if parent_label:
                label_text = parent_label.get_text(separator=' ', strip=True)
                
        if not label_text:
            label_text = field_id
            
        # Contextualize Radio/Checkbox fields with their overarching questions
        if tag_type in ['radio', 'checkbox']:
            parent_fieldset = tag.find_parent(['fieldset', 'div'])
            if parent_fieldset:
                legend = parent_fieldset.find(['legend', 'h3', 'h4', 'strong'])
                if legend:
                    q_text = legend.get_text(separator=' ', strip=True)
                    label_text = f"{q_text} ({label_text})"
                elif tag.find_previous(['h3', 'h4']):
                    prev_h = tag.find_previous(['h3', 'h4']).get_text(separator=' ', strip=True)
                    label_text = f"{prev_h} ({label_text})"
            
        fields.append({
            "id": field_id,
            "label": label_text,
            "type": tag.name if tag.name != 'input' else tag_type
        })
        
    return fields

def extract_lever_json(html_content: str) -> dict | None:
    """
    The Lever Strategy (JSON First):
    Searches the page's <script> tags for embedded JSON state data.
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    for script in soup.find_all('script'):
        if not script.string:
            continue
        # Search for Lever JSON payload. Usually stored in __INITIAL_STATE__ or window.lever
        match = re.search(r'window\.__INITIAL_STATE__\s*=\s*({(?:.|\n)*?});', script.string)
        if not match:
            match = re.search(r'window\._leverData\s*=\s*({(?:.|\n)*?});', script.string)
        
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
    return None

def extract_clean_text(html_content: str) -> str:
    """
    The Ultimate Noise Filter:
    Extracts pure human-readable text from any page.
    Removes ALL tags and metadata, leaving only the 'voice' of the company.
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Remove strictly non-content tags
    for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'noscript', 'svg', 'form']):
        tag.decompose()
        
    # Get text with better spacing
    text = soup.get_text(separator=' ', strip=True)
    
    # Clean up redundant whitespace
    text = re.sub(r'\s+', ' ', text)
    return text.strip()[:10000] # Safety truncation for LLM window

def minify_ats_dom(html_content: str) -> str:
    """
    The Semantic Operator:
    Strips 100% of non-essential HTML. 
    Only keeps the 'Skeleton' (tags + name/id/placeholder/type/label).
    """
    soup = BeautifulSoup(html_content, 'html.parser')

    # 1. Remove noise tags
    tags_to_remove = ['script', 'style', 'svg', 'nav', 'footer', 'header', 'img', 'noscript', 'path']
    for tag in soup(tags_to_remove):
        tag.decompose()
        
    # 2. Remove comments
    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()

    # 3. Strip all attributes except essential ones
    allowed_attrs = ['id', 'name', 'type', 'placeholder', 'aria-label', 'for', 'value', 'class']
    for tag in soup.find_all(True):
        attrs = dict(tag.attrs)
        for attr in attrs:
            if attr not in allowed_attrs:
                del tag.attrs[attr]
        
    # 4. Target the body
    if soup.body:
        content = soup.body
    else:
        content = soup
        
    # 5. Compress
    html = str(content)
    html = re.sub(r'\s+', ' ', html)
    html = re.sub(r'>\s+<', '><', html)
    
    return html.strip()[:15000] # High-fidelity skeleton limit
