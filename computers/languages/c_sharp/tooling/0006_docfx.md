# DocFX: API Documentation Sites

DocFX builds a static HTML site from a project's XML doc comments (the **API** section) and Markdown files (the **Docs** section). XML comment syntax: [functions](../language/0005_functions.md#xml-doc-comments).

## Install and run

DocFX is a .NET tool (package `docfx`).

| Command | Does |
|---|---|
| `dotnet tool install -g docfx` | Install as a global tool. `dotnet tool update -g docfx` to update |
| `dotnet tool install --tool-path ./tools docfx` | Install into a folder instead. Run as `./tools/docfx` |
| `docfx init` | Create a DocFX project. Asks questions; `-y` accepts the defaults, `-o <dir>` sets the folder |
| `docfx metadata docfx.json` | Only extract API metadata from the projects into `api/*.yml` |
| `docfx docfx.json` | Metadata, then build the site into `_site/` |
| `docfx docfx.json --serve` | Build, then serve on `http://localhost:8080`. `--port` changes the port |

`dnx docfx ...` (.NET 10) also runs it without installing. But `dnx` reads options like `--version` and `--help` itself: `dnx docfx --version` printed `dnx`'s own help.

## Project layout

`docfx init -y -o site` creates:

```
site/
├── docfx.json         # config
├── index.md           # home page
├── toc.yml            # top menu: Docs, API
└── docs/
    ├── introduction.md
    ├── getting-started.md
    └── toc.yml         # left menu of the Docs section
```

`docfx.json` (generated, trimmed):

```json
{
  "metadata": [
    { "src": [ { "src": "../src", "files": [ "**/*.csproj" ] } ], "dest": "api" }
  ],
  "build": {
    "content": [ { "files": [ "**/*.{md,yml}" ], "exclude": [ "_site/**" ] } ],
    "resource": [ { "files": [ "images/**" ] } ],
    "output": "_site",
    "template": [ "default", "modern" ],
    "globalMetadata": { "_appName": "", "_appTitle": "", "_enableSearch": true, "pdf": true }
  }
}
```

| Key | Meaning |
|---|---|
| `metadata.src` | Where the `.csproj` files are. Point it at the class library, e.g. `"../PacktLibrary"` |
| `metadata.dest` | Folder for the generated API YAML (`api/`) |
| `build.content` | Markdown and YAML files that become pages |
| `build.template` | Site templates. Community templates go in a folder and are added to this array |
| `globalMetadata._appTitle` | Site title |
| `globalMetadata.pdf` | Also build PDFs (`toc.pdf` per section) |

## Add a Docs page

Add the Markdown file and list it in `docs/toc.yml`. A file not in a `toc.yml` gets no menu entry.

```yaml
- name: Introduction
  href: introduction.md
- name: Getting Started
  href: getting-started.md
- name: Documenting Your Code
  href: documenting-your-code.md
```

`<xref:PacktLibrary.Utility>` in Markdown links to the API page of that type. Served page text: `Documenting Your Code See Utility .`

## Build output

Build of a class library with three types:

```
Building 3 file(s) in TocDocumentProcessor(BuildTocDocument)...
Building 3 file(s) in ConceptualDocumentProcessor(BuildConceptualDocument=>ValidateConceptualDocumentMetadata)...
Building 4 file(s) in ManagedReferenceDocumentProcessor(...)...
Applying templates to 10 model(s)...
XRef map exported.
Extracting index data from 7 html files
...
Build succeeded.

    0 warning(s)
    0 error(s)
```

- One HTML page per namespace and type: `_site/api/PacktLibrary.Utility.html`.
- `cref` links become links between API pages.
- With `"pdf": true`, the first build on Linux downloaded Chrome Headless Shell (114 MiB, via Playwright) and needs Node.js. Set `"pdf": false` to skip.

## Things that surprised

| Fact | Evidence |
|---|---|
| DocFX does not need the XML documentation file. It reads the comments from source through the `.csproj` | `docfx metadata` with no `GenerateDocumentationFile` and no `bin/`: summaries still extracted |
| DocFX resolves `<inheritdoc/>`; the compiler only copies the tag into the XML file | The generated page of `MemoryProductStore.Find` shows the interface's summary, parameter and return text |
| `<inheritdoc/>` on a **class** that implements an interface took the base class's (`object`'s) summary: "Supports all classes in the .NET class hierarchy...", not the interface's | Fixed with `<inheritdoc cref="IProductStore"/>` |

Turn on `GenerateDocumentationFile` anyway: the CS1591 warnings show which public members still lack comments, and the XML file feeds IntelliSense for consumers of the package.

## Questions

> [!question]
> Which DocFX command builds the site and serves it locally? On which port by default?

> [!answer]-
> `docfx docfx.json --serve`. Port 8080. `--port` changes it.

> [!question]
> You add `docs/faq.md`. It is built but has no menu entry. Why?

> [!answer]-
> It is not listed in `docs/toc.yml`. Add a `name`/`href` entry.

> [!question]
> Does DocFX read the compiler's XML documentation file?

> [!answer]-
> No. `docfx metadata` reads the comments from the source projects named in `metadata.src`. The XML file is for IntelliSense and package consumers.

> [!question]
> A class implementing an interface has `/// <inheritdoc/>`. Its DocFX page shows `object`'s summary. How do you fix it?

> [!answer]-
> Use `/// <inheritdoc cref="IProductStore"/>`. On the class, plain `<inheritdoc/>` took the base class's (`object`'s) comments, not the interface's.

## Sources

- [DocFX: Quick start](https://dotnet.github.io/docfx/) and [docfx.json reference](https://dotnet.github.io/docfx/reference/docfx-json-reference.html)
- [DocFX templates](https://dotnet.github.io/docfx/docs/template.html)
- [Recommended XML documentation tags: `<inheritdoc>`](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/xmldoc/recommended-tags#inheritdoc) (tools like DocFX use `cref` to link pages)
- Price (2025), *Tools and Skills for .NET 10*, ch. 6: DocFX overview p. 248; install p. 249; `GenerateDocumentationFile` and `DocumentationFile` pp. 249–250; `docfx init` and `docfx.json` pp. 252–254; `--serve` output pp. 254–255; site and PDF pp. 255–256; `toc.yml` and templates p. 257.
- Book p. 249 shows DocFX 2.78.4. Version used here: 2.81.0.
- Book p. 249 says the XML file "will then be used by DocFX". The metadata run above shows DocFX does not need it.
- Run on Linux x64 with the .NET 10 SDK (10.0.115): `docfx init -y`, `docfx metadata`, `docfx docfx.json`, `docfx docfx.json --serve --port 5430` and curl. Pages checked as HTML text, not in a browser.
