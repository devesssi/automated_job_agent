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
            
        raw_id = tag.get('id', '')
        raw_name = tag.get('name', '')
        field_id = raw_id or raw_name or ""
        field_class = " ".join(tag.get('class', []))
        
        # --- NOISE FILTER ---
        noise_patterns = [
            'chatbot', 'chat-widget', 'aiquery', 'cookie', 'search', 
            'lp-chat', 'feedback', 'ot-group', 'id_c000', 'tracking', 
            'analytics', 'googletagmanager', 'survey', 'smsConsent',
            'consent', 'gdpr', 'optanon', 'OneTrust'
        ]
        combined = (field_id + field_class).lower()
        if any(p.lower() in combined for p in noise_patterns):
            continue
            
        if not field_id:
            continue
        
        # --- Label Resolution (multi-strategy) ---
        placeholder = tag.get('placeholder', '')
        aria_label = tag.get('aria-label', '')
        label_text = ""
        
        # Strategy 1: <label for="id">
        if raw_id:
            label_tag = soup.find('label', attrs={'for': raw_id})
            if label_tag:
                label_text = label_tag.get_text(separator=' ', strip=True)
        
        # Strategy 2: Wrapping <label> parent
        if not label_text:
            parent_label = tag.find_parent('label')
            if parent_label:
                label_text = parent_label.get_text(separator=' ', strip=True)
        
        # Strategy 3: aria-label
        if not label_text:
            label_text = aria_label
            
        # Strategy 4: placeholder
        if not label_text:
            label_text = placeholder
        
        # Strategy 5: Previous sibling label or span
        if not label_text:
            prev_sib = tag.find_previous_sibling(['label', 'span', 'div'])
            if prev_sib:
                label_text = prev_sib.get_text(strip=True)
                
        # Final fallback: use the id/name itself
        if not label_text:
            label_text = field_id
            
        # Contextualize Radio/Checkbox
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
            
        # --- State Awareness ---
        current_value = tag.get('value', '') or tag.get_text(strip=True) or ""
        
        # --- Option Extraction ---
        options = []
        if tag.name == 'select':
            options = [opt.get_text(strip=True) for opt in tag.find_all('option') if opt.get_text(strip=True)]
        elif tag_type in ['radio', 'checkbox']:
            parent_fieldset = tag.find_parent(['fieldset', 'div'])
            if parent_fieldset:
                options = [l.get_text(strip=True) for l in parent_fieldset.find_all('label') if l.get_text(strip=True)]
        
        # --- Section Context ---
        section_context = ""
        prev_heading = tag.find_previous(['h1', 'h2', 'h3', 'h4', 'legend', 'strong'])
        if prev_heading:
            section_context = prev_heading.get_text(strip=True)
            
        fields.append({
            "id": field_id,
            "name": raw_name,
            "html_id": raw_id,
            "label": label_text,
            "placeholder": placeholder,
            "aria_label": aria_label,
            "tag_name": tag.name,
            "type": tag.name if tag.name != 'input' else tag_type,
            "current_value": current_value,
            "options": options,
            "section": section_context,
            "role": tag.get('role', ''),
            "aria_haspopup": tag.get('aria-haspopup', '')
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
    allowed_attrs = ['id', 'name', 'type', 'placeholder', 'aria-label', 'for', 'value', 'class', 'role', 'aria-haspopup', 'aria-expanded']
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
