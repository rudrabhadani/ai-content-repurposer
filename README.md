# AI Content Repurposer

**One article in, a week of content out: a LinkedIn post, an X/Twitter thread, a newsletter blurb, an Instagram caption and SEO tags.**

Writing a good article takes hours, and rewriting it for every channel shouldn't. This tool turns any blog post or URL into channel-native content in your tone, without inventing facts.

![screenshot](screenshot.png)

## What it does
- **Input:** paste text or give a URL. The main article text is extracted automatically.
- **Outputs:** a LinkedIn post with hashtags, an X/Twitter thread (each post under 270 characters), a newsletter blurb, an Instagram caption, an SEO title (under 60 characters), a meta description (under 155 characters) and key takeaways.
- **Controls:** tone (professional, friendly, bold, educational), target audience and thread length.
- **Faithful to the source:** the model is told never to invent statistics, quotes or results.
- **One-click copy** for every block, and a JSON download for scheduling tools.
- **Demo mode** (no API key): a word-frequency model picks the key sentences, so the layout is testable for free.

## Run locally
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...      # optional - demo mode without it
streamlit run app.py                     # open /?demo=1 to run on the sample article
```

## Adapting it for a business
Add the client's brand voice guide to the prompt, push posts straight to Buffer, Hootsuite or the LinkedIn API, process a whole blog archive in one batch, or trigger it from n8n whenever a new post is published.

## Tech
Python · Claude API (structured outputs) · BeautifulSoup · Streamlit

*The sample article was written for this demo.*
