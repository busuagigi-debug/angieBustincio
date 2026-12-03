# Análisis de resultados

**Proyecto NAHO — Contrataciones de municipalidades distritales de Puno, 2021–2025**

> Todos los valores provienen del pipeline ejecutado sobre datos reales OSCE/OECE–SEACE.
> Ningún resultado constituye prueba de corrupción, fraude o responsabilidad administrativa.

## 1. Corpus

| Indicador | Valor |
|---|---|
| Ítems adjudicados | 3 667 |
| Municipalidades distritales | 97 |
| Provincias | 13 |
| Proveedores únicos | 1 746 |
| Procedimientos | 3 572 |
| Monto total | S/ 1 279 859 202,54 |
| Monto medio | S/ 349 020,78 |
| Monto mediano | S/ 104 931,00 |
| Monto máximo | S/ 25 102 278,65 |
| Monto mínimo | S/ 92,20 |
| Coeficiente de variación | 3,09 |
| Asimetría | 10,01 |

La distribución es fuertemente asimétrica (media 3,3 veces la mediana), lo que
justifica el uso de medidas robustas, transformación logarítmica y algoritmos
basados en densidad local.

## 2. Concentración (HHI)

| Indicador | Valor |
|---|---|
| HHI global | 52,41 |
| HHI normalizado | 0,0047 |
| N efectivo | 190,82 |
| Top 1 | 2,37 % |
| CR3 | 6,57 % |
| Mediana municipal del HHI | 1 321,20 |
| Municipalidades con HHI > 2 500 | 25 |
| Municipalidades con HHI > 1 500 | 41 |
| Municipalidades no concentradas | 56 |

El mercado departamental está desconcentrado, pero la realidad municipal es
heterogénea. Los HHI más altos corresponden a distritos con pocos proveedores:

| Municipalidad | HHI | N proveedores |
|---|---:|---:|
| ANAPIA | 7 132,25 | 3 |
| AMANTANI | 6 889,32 | 4 |
| ATUNCOLLA | 6 454,10 | 18 |
| TIQUILLACA | 5 974,91 | 6 |
| VILAVILA | 5 349,74 | 7 |

Los HHI más bajos: NUÑOA (375,80), AYAPATA (383,63) y ANANEA (426,35).
La lectura correcta del HHI exige acompañarlo del número de proveedores y del
N efectivo: con tres oferentes el índice es alto por construcción matemática.

## 3. Ley de Benford

| Nivel | n | χ² | gl | p | MAD | Conformidad | Dígito más desviado |
|---|---:|---:|---:|---:|---:|---|---|
| Primer dígito | 3 667 | 634,45 | 8 | < 0,001 | 0,0374 | No conformidad | 2 (+8,45 pp) |
| Dos dígitos | 3 667 | 820,09 | 89 | < 0,001 | 0,0042 | No conformidad | 65 (+1,16 pp) |

Solo **4 de 97** municipalidades cumplen simultáneamente `n ≥ 100` y rango
dinámico suficiente. Por tanto, la prueba describe el agregado y no permite
concluir que todas las entidades presenten el mismo patrón. El exceso del
dígito 2 es una señal que amerita revisión, no una prueba de manipulación.

## 4. Red bipartita

| Métrica | Valor |
|---|---:|
| Nodos | 1 843 |
| Municipalidades | 97 |
| Proveedores | 1 746 |
| Aristas | 2 754 |
| Densidad bipartita | 0,0163 |
| Componentes conexas | 2 |
| Componente mayor | 99,78 % |
| Grado promedio | 2,99 |
| Grado máximo | 88 |
| Proveedores compartidos | 306 (17,53 %) |
| Modularidad | 0,8057 |
| Comunidades | 37 |

La red está dominada por una componente gigante y presenta una modularidad
elevada: la contratación se organiza en subredes con poca conexión entre sí.
La mayoría de proveedores atiende a una sola municipalidad, lo que sugiere
mercados locales con oferta limitada. Los 306 proveedores compartidos son
puentes potenciales entre subredes.

## 5. Patrones atípicos

### Municipalidades

| Método | Marcadas |
|---|---:|
| Isolation Forest | 5 |
| LOF | 5 |
| z robusto | 15 |
| Consenso ≥ 2 métodos | 7 |
| Consenso 3 métodos | 1 |

Casos de mayor índice: ANAPIA (99,07; 3 métodos), SAN MIGUEL PUNO (95,77; 2),
ATUNCOLLA (94,43; 2), CUTURAPI (93,71; 2) y AMANTANI (93,71; 2). Los motivos
combinan concentración alta, intermediación alta, muchos proveedores o
desviación de Benford. Son señales para revisión documentaria.

### Proveedores

| Método | Marcados |
|---|---:|
| Isolation Forest | 88 |
| LOF | 88 |
| z robusto | 122 |
| Consenso ≥ 2 métodos | 88 |
| Consenso 3 métodos | 21 |

Los proveedores con mayor índice combinan cobertura territorial amplia, montos
elevados y centralidad en la red. El mayor caso es GRUPO SANTA FE S.A.C.
(73 municipalidades, S/ 28,67 millones, índice 99,57, 3 métodos). La amplitud
territorial puede reflejar especialización o economías de escala; no se
interpreta como irregularidad.

## 6. Inferencia

| Prueba | Variable | Estadístico | p | p Holm | Conclusión |
|---|---|---:|---:|---:|---|
| Spearman | HHI vs n.º de proveedores | ρ = −0,678 | < 0,001 | < 0,001 | Asociación negativa muy significativa |
| Spearman | HHI vs índice de atipicidad | ρ = 0,441 | < 0,001 | < 0,001 | Asociación positiva muy significativa |
| Kruskal–Wallis | HHI por provincia | H = 41,08 | < 0,001 | — | Diferencias entre provincias |
| Mann–Whitney | HHI rural vs urbano | U = 421 | 0,024 | 0,098 | No significativo tras Holm |
| Mann–Whitney | Monto rural vs urbano | U = 199 | 0,279 | 0,318 | Sin evidencia |
| χ² | Ruralidad vs tipo de proceso | χ² = 0,12 | 0,731 | — | Independencia |

La asociación HHI–atipicidad es moderada (ρ = 0,44): la concentración explica
parte de la atipicidad, pero no toda. El contraste rural–urbano pierde
significancia al corregir por comparaciones múltiples, en parte por el reducido
grupo urbano (n = 6).

## 7. Lectura integrada

1. El mercado departamental es competitivo en el agregado, pero existen
   **bolsones locales** de alta concentración.
2. La desviación agregada de Benford y la modularidad elevada son compatibles
   con prácticas locales recurrentes; no prueban fraude.
3. El índice compuesto permite **priorizar** un conjunto acotado de
   municipalidades y proveedores para revisión documentaria.
4. La validación requiere datos del OCI, sanciones y precios de referencia.

## 8. Limitaciones

- Solo ítems adjudicados publicados; sin procesos desiertos ni contratos modificatorios.
- Ruralidad operacional, no oficial.
- Ausencia de variables de capacidad institucional, presupuesto y precios de referencia.
- Sin variable criterio (sanciones/denuncias) para validar la clasificación.
- Diseño asociativo; no permite inferencia causal.
