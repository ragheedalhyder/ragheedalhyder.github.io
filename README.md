# Ragheed Alhyder's academic website

Built with Quarto and deployed to [GitHub Pages](https://ragheedalhyder.github.io/).

- Edit publication records in data/publications.json. Keep existing record IDs and URLs stable and avoid duplicating a preprint when its journal version appears. Use the published DOI for published articles; leave it blank if a journal version does not yet have one.
- Edit the professional profile, homepage, research topics, and CV in scripts/build_content.py. Profile links are in data/site.json.
- Use Quarto 1.10.19 and Python 3.9 or later. Run quarto render locally to regenerate and check the pages. A push to main runs the same build and validation before deploying.
- Locally hosted papers and abstracts retain their source links and license information. For other papers, the site links to the original records and labels summaries as such.
