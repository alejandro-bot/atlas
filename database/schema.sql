CREATE DATABASE IF NOT EXISTS prueba_tecnica;
USE prueba_tecnica;

CREATE TABLE clientes (
    id_cliente INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    ciudad VARCHAR(50) NOT NULL,
    fecha_registro DATE NOT NULL
);

CREATE TABLE productos (
    id_producto INT AUTO_INCREMENT PRIMARY KEY,
    categoria VARCHAR(50) NOT NULL,
    precio DECIMAL(10,2) NOT NULL
);

CREATE TABLE ventas (
    id_venta INT AUTO_INCREMENT PRIMARY KEY,
    id_cliente INT NOT NULL,
    id_producto INT NOT NULL,
    fecha_venta DATE NOT NULL,
    cantidad INT NOT NULL,
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente),
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
);

INSERT INTO clientes (nombre, ciudad, fecha_registro) VALUES
('Juan Pérez', 'Bogotá', '2023-01-15'),
('María López', 'Medellín', '2023-02-20'),
('Carlos Gómez', 'Cali', '2023-03-05'),
('Ana Torres', 'Bogotá', '2023-03-25'),
('Luis Ramírez', 'Barranquilla', '2023-04-10');

INSERT INTO productos (categoria, precio) VALUES
('Electrónica', 500.00),
('Electrónica', 1500.00),
('Hogar', 200.00),
('Hogar', 750.00),
('Ropa', 100.00);

INSERT INTO ventas (id_cliente, id_producto, fecha_venta, cantidad) VALUES
(1, 1, '2023-05-01', 2),
(1, 3, '2023-05-15', 1),
(2, 2, '2023-06-05', 1),
(3, 4, '2023-06-20', 3),
(3, 1, '2023-06-25', 1),
(4, 5, '2023-07-10', 4),
(5, 1, '2023-07-15', 2),
(5, 2, '2023-07-20', 1);