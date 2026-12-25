"""The colours of each rebuilt town, shared by its city_<town>_*.py sets so that they match.

Every town uses the same roles, in its own land's hues. PALE leads (ribs, frames, trims that must read from far), WALLS and ROOFS vary from house
to house, FOOT goes into the ground, METAL is the thing that lifts and binds, ACCENT is for doors, cloth and signs only. LIGHT and WARM are for
meshes named _GLOW: they are deep on purpose, because Neon washes a bright colour out to white or yellow.
"""
WARM = 0xA2651F  # lamplight, the same everywhere
TOWNS = {
    # Sound holds things up. The gentlest town: mint, ivory and brass, with coral doors.
    "bellmeadow": dict(PALE=0xE4DFC6, WALLS=(0xD6CFAF, 0xBFD0C0, 0xC8C2D6, 0xD9BFA8), ROOFS=(0x4F9473, 0x56628F, 0x3F8780, 0x7B6FA8), FOOT=0x39434E,
                       STONE=0x8A96A0, METAL=0xC9A54E, ACCENT=(0xD9512E, 0xE8744A), DEEP=0x2C3150, WOOD=0x7A6242, LIGHT=0x3FA887),
    # Still water that stands on edge; lanterns lit from below.
    "reedwick": dict(PALE=0xCFD6B8, WALLS=(0x8FA08A, 0xB5AD85, 0x7E9A94, 0xA58F78), ROOFS=(0x3C5F52, 0x5E7A3E, 0x2F6A6A, 0x6B4A63), FOOT=0x2A332F,
                     STONE=0x6B7568, METAL=0xB0703F, ACCENT=(0xAE3577, 0xC95A94), DEEP=0x1F3A3C, WOOD=0x6B5342, LIGHT=0x5E9E2E),
    # Tides that stay where they are put.
    "tideharbor": dict(PALE=0xE9E2CC, WALLS=(0xD8CDB0, 0xA9C4C2, 0xE0B8A0, 0xB9C3D4), ROOFS=(0xB65C43, 0x33607E, 0x3F827C, 0x9E4D39), FOOT=0x2A3440,
                       STONE=0x9C9785, METAL=0xD0A045, ACCENT=(0xE0603C, 0xF0803A), DEEP=0x24425C, WOOD=0x7A5539, LIGHT=0x1F93A8),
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
