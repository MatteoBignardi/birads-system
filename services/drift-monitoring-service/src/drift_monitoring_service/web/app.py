from collections.abc import Mapping
from birads_common.runtime import Authorizer, Handler, new_app
from .api.api import register_routes
from birads_common.contracts import contract_path


def create_app(handlers: Mapping[str, Handler] | None = None,
               authorizer: Authorizer | None = None):
    app = new_app(contract_path("drift-monitoring-service"), handlers, authorizer)
    register_routes(app)
    return app


app = create_app()
