"""Map views locked on South Africa: no dragging, scrolling, zooming or rotating. Tooltips still work."""
import pydeck as pdk


def locked_view(latitude: float, longitude: float, zoom: float, pitch: float = 0, bearing: float = 0):
    """Return (views, view_state) for pdk.Deck: the map stays exactly where it is put."""
    state = pdk.ViewState(latitude=latitude, longitude=longitude, zoom=zoom, min_zoom=zoom, max_zoom=zoom,
                          pitch=pitch, bearing=bearing, min_pitch=pitch, max_pitch=pitch)
    return [pdk.View(type="MapView", controller=False)], state
