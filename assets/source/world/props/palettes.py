"""The colours of each rebuilt town, shared by its city_<town>_*.py sets so that they match.

Every town uses the same roles, in its own land's hues. PALE leads (ribs, frames, trims that must read from far), WALLS and ROOFS vary from house
to house, FOOT goes into the ground, METAL is the thing that lifts and binds, ACCENT is for doors, cloth and signs only. LIGHT and WARM are for
meshes named _GLOW: they are deep on purpose, because Neon washes a bright colour out to white or yellow.
"""
WARM = 0xA2651F  # lamplight, the same everywhere
TOWNS = {
    # Sound holds things up. Old pale stone, green bronze and lead roofs; the doors are oxblood.
    "bellmeadow": dict(PALE=0xC9C2AC, WALLS=(0xA8A18C, 0x97A093, 0xB3A78F, 0x8F8C86), ROOFS=(0x3F6657, 0x4A5260, 0x54705F, 0x5A4F4A), FOOT=0x33383A,
                       STONE=0x7F8480, METAL=0x8C7440, ACCENT=(0x7A3328, 0x8F4A33), DEEP=0x262C36, WOOD=0x5E4A33, LIGHT=0x3FA887),
    # Still water that stands on edge; lanterns lit from below. Peat-black timber, reed, moss and wet stone.
    "reedwick": dict(PALE=0xA9A788, WALLS=(0x6E705A, 0x827A5C, 0x5F6A60, 0x776552), ROOFS=(0x3B4A38, 0x55592F, 0x36504C, 0x4A3F38), FOOT=0x23291F,
                     STONE=0x5E6659, METAL=0x7E5738, ACCENT=(0x6B2F3F, 0x7D4A3A), DEEP=0x18282A, WOOD=0x4A3A2B, LIGHT=0x5E9E2E),
    # Tides that stay where they are put. Tarred hulls, sea-worn granite and green copper: a harbour that expects storms.
    "tideharbor": dict(PALE=0xBDB7A4, WALLS=(0x8E8F88, 0x6F7F86, 0x9A8C78, 0x5E6A74), ROOFS=(0x34444F, 0x2F5560, 0x4E7A6C, 0x3E3A3C), FOOT=0x20272E,
                       STONE=0x777970, METAL=0x8A6A3A, ACCENT=(0x8A3A2A, 0xA5552F), DEEP=0x16303F, WOOD=0x4E3A2B, LIGHT=0x1F93A8),
    # Solid mirages and sun engines.
    "saffron_wells": dict(PALE=0xF0DDB2, WALLS=(0xD6BE90, 0xC58F6B, 0xE2B878, 0xB97A58), ROOFS=(0x3D8F88, 0xDD9C30, 0xA6432F, 0x37667A), FOOT=0x4B2F2A,
                          STONE=0xB98F63, METAL=0xE0A838, ACCENT=(0xB23D27, 0xD4582E), DEEP=0x6B2F3C, WOOD=0x64412E, LIGHT=0xB07A12),
    # Magma in pipes; basalt that grows where it is told.
    "cinder_quay": dict(PALE=0xB9AC98, WALLS=(0x6E6460, 0x8E4B39, 0x857B6E, 0x5F5A66), ROOFS=(0x3A3436, 0x64877A, 0x7E3428, 0x4E433D), FOOT=0x242022,
                        STONE=0x544C4C, METAL=0xC98A3A, ACCENT=(0xD8642A, 0x5FA08E), DEEP=0x2A2422, WOOD=0x43322A, LIGHT=0xA8380C),
    # Lightning on tap.
    "highwatch": dict(PALE=0xD5DAE2, WALLS=(0x8A93A6, 0xA9A89E, 0x6C7690, 0x9AA7B4), ROOFS=(0x2F3A58, 0x3E6F78, 0x4A3F6E, 0x5A9383), FOOT=0x22262F,
                      STONE=0x646C7C, METAL=0xB8693C, ACCENT=(0xDDA83A, 0xE5952A), DEEP=0x2B303B, WOOD=0x4B3C36, LIGHT=0x5A78D8),
    # Time that has frozen, and one warm hearth.
    "rimeford": dict(PALE=0xD9E6F0, WALLS=(0x7B88A3, 0x9FB4C8, 0x6A6F8E, 0x8C7F86), ROOFS=(0x42516D, 0x5B4A72, 0x2F5F7E, 0x7A3A3A), FOOT=0x232838,
                     STONE=0x64708C, METAL=0xCB9444, ACCENT=(0xBC3F2E, 0xD65A36), DEEP=0x2B2F4A, WOOD=0x5C4640, LIGHT=0x3C94C8),
}
