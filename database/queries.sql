SELECT 
    YEAR(v.fecha_venta) as año,
    MONTH(v.fecha_venta) as mes,
    p.categoria,
    SUM(v.cantidad * p.precio) as ventas_totales,
    COUNT(v.id_venta) as numero_ventas
FROM ventas v
JOIN productos p ON v.id_producto = p.id_producto
GROUP BY YEAR(v.fecha_venta), MONTH(v.fecha_venta), p.categoria
ORDER BY año, mes, p.categoria;

SELECT 
    c.nombre,
    c.ciudad,
    SUM(v.cantidad * p.precio) as total_compras,
    COUNT(v.id_venta) as numero_compras
FROM clientes c
JOIN ventas v ON c.id_cliente = v.id_cliente
JOIN productos p ON v.id_producto = p.id_producto
WHERE v.fecha_venta >= DATE_SUB(CURDATE(), INTERVAL 1 YEAR)
GROUP BY c.id_cliente, c.nombre, c.ciudad
ORDER BY total_compras DESC
LIMIT 5;

CREATE OR REPLACE VIEW vista_clientes_compras AS
SELECT 
    c.nombre as cliente,
    c.ciudad,
    COALESCE(SUM(v.cantidad * p.precio), 0) as total_compras,
    MAX(v.fecha_venta) as ultima_fecha_compra,
    COUNT(v.id_venta) as numero_compras
FROM clientes c
LEFT JOIN ventas v ON c.id_cliente = v.id_cliente
LEFT JOIN productos p ON v.id_producto = p.id_producto
GROUP BY c.id_cliente, c.nombre, c.ciudad
ORDER BY total_compras DESC;