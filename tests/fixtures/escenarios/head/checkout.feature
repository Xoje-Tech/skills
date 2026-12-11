# language: es
Característica: Pagar
  Escenario: Pago con tarjeta
    Dado un carrito con 2 productos
    Cuando pago con tarjeta
    Entonces veo el recibo con el total
