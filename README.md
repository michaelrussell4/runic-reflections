# Runic Reflections

Welcome to **Runic Reflections**! This is a digital collection of poetry, essays, reviews, and short stories created by **Mike**. Here, you will find a variety of works that explore themes of spirituality, philosophy, the human condition, and linguistic creativity.

## About

The purpose of **Runic Reflections** is to share my thoughts and expressions across multiple literary forms—from poetry and philosophical essays to reviews and short stories. My reasons for writing vary; sometimes I aim to analyze complex theological dilemmas or epistemological questions, while other times I simply want to play with words or capture an absurdity. My hope is that by making these works accessible, I can share my unique perspective and inspire thought, curiosity, and enjoyment.

## How the Site Works

I built **Runic Reflections** using [Pelican](https://getpelican.com/), a static site generator that transforms simple Markdown files into a polished website. Each piece begins as a Markdown file, allowing me to focus on the words themselves. With a simple `git push`, I can bring new creations to life on the site. As a professional coder, building this website was a fun project that combined my skills and interests.

The site also automatically compiles published poetry into a beautifully formatted EPUB ebook during the build process, making the poetry collection available for offline reading in standard e-readers.

## Explore the Collection

Feel free to explore the site, browse by category (Poetry, Essays, Short Stories, Reviews), filter by thematic tags, and enjoy this evolving collection.

## Get Involved

If you have any feedback or would like to connect, feel free to reach out. Your thoughts and insights are always welcome!

Thank you for visiting **Runic Reflections**!

---

> - In the beginning was the Word…  
> - <span class="float-right -mt-3 font-bold">– John 1:1</span>

## License

This project is licensed under the Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International License—see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [Pelican](https://getpelican.com/) for the static site generation.

## Writing New Content

Run `uv run inv new` for an interactive prompt that grabs text from your clipboard (or terminal / file), stamps the current date, wraps poems cleanly, and saves the file into `content/poetry/`.

You can also pass flags directly, e.g.:

```bash
uv run inv new --title "My Poem" --clipboard --tag
```

Poems use fenced `:::poem` blocks—just paste plain lines with blank lines between stanzas (no `> -` prefixes needed):

```markdown
:::poem
First line of the stanza
Second line of the stanza

First line of the second stanza
:::
```

Inline Markdown (`*italics*`, `**bold**`, links) works normally inside lines, and regular `>` blockquotes in `## Notes` or essays render as prose quotes.

Tags are added automatically by GitHub Actions on push to `main` for any entry missing a `Tags:` header (or with an empty `Tags:` line).

## Running locally

Run `uv run inv build` to compile Tailwind CSS, compile the EPUB, and build the site.
Run `uv run inv serve` to serve the site locally at `http://localhost:8000`.
