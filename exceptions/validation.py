class VideoStreamNotFoundError(Exception):
    pass

class InvalidContentError(Exception):
    pass

class InvalidContentTypeError(Exception):
    pass

class ResolutionTooHighError(Exception):
    pass

class ResolutionTooLowError(Exception):
    pass

class FpsTooHighError(Exception):
    pass

class FpsTooLowError(Exception):
    pass

class VideoTooLongError(Exception):
    pass

class VideoTooShortError(Exception):
    pass

class VideoFileTooBigError(Exception):
    pass