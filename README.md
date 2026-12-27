# Mikado skills

Skills for Claude Code that help an architect who works in Archicad. There is one skill now:

| Skill | What it does |
|---|---|
| [mikado-model-check](skills/mikado-model-check/SKILL.md) | Reads the open Archicad project and writes a Hungarian report: missing or wrong sheets, model data, Romanian stair and room limits. It also holds the office's method for sheets and sections. |

**Magyar telepítési leírás: [INSTALL.hu.md](INSTALL.hu.md)**

- The program only reads. It cannot change, save or publish a project.
- It does not approve a design. The architect and the licensed specialists do.
- Tested with Archicad 30 INT and Tapir 3.1.0 on macOS. The tests also run without Archicad. Windows is not tested yet.
- Do not put project files, reports or drawings in this repository. It is public.

Needs: Archicad, the [Tapir add-on](https://github.com/ENZYME-APD/tapir-archicad-automation) (separate project, MIT licence, not included here), Python 3.9 or newer, Claude Code.

No licence is chosen yet, so the usual copyright rules apply.
