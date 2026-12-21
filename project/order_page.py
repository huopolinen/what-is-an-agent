class Server:
    def __init__(self):
        self.orders = []

    def create_order(self, supplier):
        self.orders.append(supplier)

    def suppliers_with_chat(self):
        return list(self.orders)


class OrderPage:
    def __init__(self, server):
        self.server = server
        self.orders = list(server.orders)
        self.chats = server.suppliers_with_chat()

    def form_order(self, supplier):
        self.server.create_order(supplier)
        self.orders = list(self.server.orders)

    def buttons(self, supplier):
        if supplier not in self.orders:
            return ["Сформировать заказ"]
        if supplier in self.chats:
            return ["Отправить в чат"]
        return []
