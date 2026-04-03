import os
from playwright.async_api import async_playwright

async def generate_pdf(markdown_content: str, output_path: str):
    """
    Renders Markdown content as a professional PDF using a headless browser.
    """
    html_template = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <style>
            body {{
                font-family: 'Helvetica', 'Arial', sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 800px;
                margin: 40px auto;
                padding: 20px;
                background-color: #fff;
            }}
            h1 {{
                color: #2c3e50;
                border-bottom: 2px solid #eee;
                padding-bottom: 10px;
                text-align: center;
                text-transform: uppercase;
                letter-spacing: 2px;
            }}
            h2 {{
                color: #2980b9;
                border-bottom: 1px solid #eee;
                margin-top: 30px;
                padding-bottom: 5px;
            }}
            p, li {{
                font-size: 11pt;
            }}
            ul {{
                padding-left: 20px;
            }}
            .contact-info {{
                text-align: center;
                font-size: 10pt;
                color: #7f8c8d;
                margin-bottom: 30px;
            }}
            hr {{
                border: 0;
                border-top: 1px solid #eee;
                margin: 40px 0;
            }}
        </style>
    </head>
    <body>
        {markdown_to_html(markdown_content)}
    </body>
    </html>
    """
    
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.set_content(html_template)
        await page.pdf(path=output_path, format="A4", margin={"top": "1cm", "bottom": "1cm", "left": "1cm", "right": "1cm"})
        await browser.close()
        print(f"Successfully generated PDF: {output_path}")

def markdown_to_html(md: str) -> str:
    """
    Simple, first-principles Markdown to HTML converter.
    Handles headers, bullet points, and paragraphs.
    """
    html = []
    lines = md.split('\n')
    in_list = False
    
    for line in lines:
        line = line.strip()
        if not line:
            if in_list:
                html.append('</ul>')
                in_list = False
            continue
            
        if line.startswith('# '):
            html.append(f'<h1>{line[2:]}</h1>')
        elif line.startswith('## '):
            html.append(f'<h2>{line[3:]}</h2>')
        elif line.startswith('- '):
            if not in_list:
                html.append('<ul>')
                in_list = True
            html.append(f'<li>{line[2:]}</li>')
        elif line.startswith('Email: '):
            html.append(f'<div class="contact-info">{line}</div>')
        elif line == '---':
            html.append('<hr>')
        else:
            if in_list:
                html.append('</ul>')
                in_list = False
            html.append(f'<p>{line}</p>')
            
    if in_list:
        html.append('</ul>')
        
    return '\n'.join(html)
