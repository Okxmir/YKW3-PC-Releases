# Single-screen app checks

The reference images show five stacked LCD menus in the Windows build. The native SDL runtime provided all captures at 1920 × 1080 through isolated game profiles. This is a desktop game. The in-app web browser cannot display its GPU layers. No source artwork was generated for these changes.

| Reference problem | Change | In-game evidence |
| --- | --- | --- |
| The Mirapo list covered the destination. | Keep the live destination and location label in a separate preview beside the scrollable choices. | [Destination](../essais/menuB/mirror.png) and [region](../essais/menuB/mirror3.png) |
| The weather advisory covered the forecast and a fragment of the presenter reached the X action. | Keep the two forecasts distinct and exclude the presenter's sprite from the isolated button. | [Bulletin](../essais/menuB/weather.png) and [switch](../essais/menuB/weather2.png) |
| The treasure list hid the hint drawing. | Give the clue and entries independent areas. Put the localized hint below both. | [Clue](../essais/menuB/maps.png) and [loot](../essais/menuB/loot.png) |
| The Spots panel obscured the newspaper and clipped cards. | Preserve the full newspaper. Keep five columns and place arrows in the margins. | [First page](../essais/menuB/spots.png) and [last page](../essais/menuB/moreSpots.png) |
| Quest status stamps and the grid covered text. | Move completion art off the text, preserve notes, separate the gallery and expose its complete buttons. | [Quest](../essais/menuB/quests.png) and [scrolled](../essais/menuB/scroll.png) |

Run `python work/MenuUI/check.py menuB menudeB menuitB menuesB menuKitFr` from the workspace. The check covers the stored scenes and recorded hit zones, plus the installer manifest. The English test includes scrolling. The French run uses the extracted engine and the existing French module and assets. These checks do not cover every individual quest, forecast or destination.
