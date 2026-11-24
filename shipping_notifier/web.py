from flask import Flask, jsonify


def create_app(store):
    app = Flask(__name__)

    @app.route("/healthz")
    def healthz():
        return jsonify(status="ok")

    @app.route("/shipments")
    def shipments():
        return jsonify(shipments=[shipment.to_dict() for shipment in store.list_shipments()])

    @app.route("/shipments/<order_id>")
    def shipment(order_id):
        found = store.get_by_order(order_id)
        if found is None:
            return jsonify(error="shipment not found", orderId=order_id), 404
        return jsonify(found.to_dict())

    return app
