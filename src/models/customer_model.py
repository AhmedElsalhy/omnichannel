
from src.extensions import db
from src.models.db_schemes.customer import Customer


class CustomerModel:

    @staticmethod
    def create(
        name: str | None = None,
        phone: str | None = None,
        source: str = "whatsapp",
    ) -> Customer:
        customer = Customer(
            name=name,
            phone=phone,
            source=source,
        )

        db.session.add(customer)
        db.session.flush()

        return customer

    @staticmethod
    def get_by_id(customer_id: int) -> Customer | None:
        return db.session.get(Customer, customer_id)

    @staticmethod
    def get_by_phone(phone: str) -> Customer | None:
        return Customer.query.filter_by(phone=phone).first()

    @staticmethod
    def get_all() -> list[Customer]:
        return Customer.query.all()

    @staticmethod
    def update(customer: Customer, **kwargs) -> Customer:
        allowed_fields = {"name", "phone", "source"}

        for field, value in kwargs.items():
            if field in allowed_fields:
                setattr(customer, field, value)

        db.session.flush()
        return customer

    @staticmethod
    def delete(customer: Customer) -> None:
        db.session.delete(customer)
        db.session.flush()
