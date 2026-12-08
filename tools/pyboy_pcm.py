"""Read only the stereo pairs written in this display tick."""
def pcm(game):
    # PyBoy's raw_buffer_head counts interleaved int8 bytes (L then R).
    # Some releases expose ndarray whose slicing treats it as a row count
    # instead, including unwritten data from the previous long display tick.
    return game.sound.ndarray[:game.sound.raw_buffer_head // 2]
