# Archicad API notes

Seen on Archicad 30.0.0 (build 3001) and 30.1.0 INT with Tapir 3.1.0 on macOS, December 2026. Check again after each update. The read-only check must not use the writing commands on this page.

## Safety order for a writing task

1. Working copy only. The original project file is never opened. One working file: each save goes in place.
2. Read the state, show what will change, get the yes, write, read back, look at the picture, then save.
3. Save before a step that creates or moves sheets. Keep every step in a script, so it can be repeated after a crash.
4. Delete and redraw only your own elements. Keep their ids.
5. Compare the number of elements and the untouched sheets before and after.

## Crashes (seen)

- `API.GetPropertyValuesOfElements` with an empty list. Use the Tapir command, and never send an empty list.
- `CreateLayout`, twice, while the book was being renumbered. The probable cause is a sibling id from another part.
- After a crash the file is locked. Archicad asks for „Open with Exclusive Access", and a person must press it. The saved file was intact both times.

## Reading

- **With a sheet or a section in front, `GetElementsByType` returns no model elements and no error.** Bring the floor plan to the front first.
- `GetDatabases` does not list the floor plan, so its elements cannot be asked for from another window. `GetElementsByType` with the databases of the sections and elevations works from any window, but it is not complete (1004 of 1260 elements in one test). Ask the person for the floor plan (F2) for a full read.
- Error 4001: Archicad is busy, or a dialog is open. Error 4002: the parameters do not match the schema.
- „Up to date" on a drawing is not proof. Look at the picture.
- Opening a second file from the shell (`open -a`) while a project is open does not switch the project by itself: it leaves a lock file and can wait for an answer on the screen. The person at the computer finishes it. After any opening read `GetProjectInfo` and compare the path before you read the model.
- `GetProjectInfoFields`, `GetGeoLocation`, `GetKeynotes` and the view settings can be read. `GetMissingLibPartNames` needs parameters (error 4002 without them).
- Two drawings of one view can show different things, because each drawing has its own frame. The API result alone does not prove that two sheets are equal: look at the picture.
- Stairs have no 3D box in the API.
- Cut heights: intersect the 3D bodies with the cut plane. A bounding box gives wrong heights on a sloped roof or terrain.

## Views and layers

- The layers of an existing view cannot be changed. Hide them in the window with `ModifyLayers`, create the view, show them again. Hidden state belongs to the window.
- A section made in „Drawing" mode cannot use a renovation filter. A live section can.

## Drawing

- `CreateLines` makes line **types**, not lines. Use `CreatePolylines`.
- New 2D fills go behind the cut fills of a live section. Give `drawIndex` 13 to the fills and 14 to lines, labels, texts and dimensions, and put a white fill under the layers. Move your own older texts to 14 too, because the new fills can hide them.
- A drawing placed with `CreateDrawings` can get a default title. Set `titleLibraryPartIndex` to 0 inside `typeSpecificDetails` and read it back. Directly under `details` the call fails with error 4002.
- The anchor of a text label must be on the side of its leader. For a label on the left, the end point is the left edge of the text box.
- Level marks can show a decimal comma, depending on the computer. Custom text with a point solves it, but that text no longer follows the height.
- Copy the style of a label, text or hatch from the architect's own element. Do not build it from numbers. Two hatches can look alike.

## Model changes

- Before you split an element, read `GetSolidElementLinks`. The new part does not take over the cut-outs.
- One element has one renovation status. An old wall with new insulation must become two walls before the filters can show it.
- After a wall split, check that windows keep their reveal depth, and cut the openings in the new layer too.
- A library added with `AddLibraries` is lost if the file is not saved.
