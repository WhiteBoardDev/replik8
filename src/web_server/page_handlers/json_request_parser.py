from pydantic import BaseModel
import io
from tracker.InvalidUserInputError import InvalidUserInputError
from web_server.page_handlers.PageHandlerAbs import RequestAttrs


_max_payload = 2_000_000


def parse_json_request[T: BaseModel](
    req: RequestAttrs, model: type[T]
) -> InvalidUserInputError | T:
    if req.content_type != "application/json":
        return InvalidUserInputError("ContentType must be application/json")
    elif (
        req.content_length is None
        or req.content_length > _max_payload
        or req.content_length == 0
    ):
        return InvalidUserInputError(
            f"ContentLength must be between 1 and {_max_payload}"
        )
    else:
        with io.StringIO() as input_buff:
            input_buff.write(req.rfile.read(req.content_length).decode())
            try:
                json_parsed = model.model_validate_json(input_buff.getvalue())
                return json_parsed
            except:
                return InvalidUserInputError("Unable to parse input json")
