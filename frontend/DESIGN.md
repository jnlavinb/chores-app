# Sistema de Diseño de Chores App

Este documento centraliza las definiciones técnicas y las decisiones estratégicas que guían la apariencia y la experiencia de usuario de la aplicación.

## Filosofía de Diseño

El diseño busca llevar al usuario desde un estado de "saturación" a uno de "calma y logro". Para ello, la personalidad de la marca se define con tres atributos: **Confiable, tranqui y Motivacional**.

## 1. Paleta de Colores ("Flujo Enfocado")

La paleta se basa en la regla 60-30-10 para mantener el equilibrio visual.

### Colores Principales
- **Primario (Marca, Acciones Principales):**
  - Nombre: Azul Océano Profundo
  - HEX: `#0A3D62`
  - CSS Var: `hsl(var(--primary))`
- **Secundario (Estados Activos, Info Secundaria):**
  - Nombre: Verde Azulado Sereno
  - HEX: `#3C6E71`
  - CSS Var: `hsl(var(--secondary))`
- **Acento (Llamadas a la acción importantes):**
  - Nombre: Coral Energético
  - HEX: `#FF6B6B`
  - CSS Var: `hsl(var(--accent))`

### Colores Neutros
- **Fondo Principal (Body):**
  - HEX: `#F8F9FA`
  - CSS Var: `hsl(var(--background))`
- **Superficie (Cards):**
  - HEX: `#FFFFFF`
  - CSS Var: `hsl(var(--card))`
- **Texto Principal:**
  - HEX: `#212529`
  - CSS Var: `hsl(var(--foreground))`
- **Texto Secundario:**
  - HEX: `#6C757D`
  - CSS Var: `hsl(var(--muted-foreground))`

### Colores Semánticos
- **Éxito:**
  - HEX: `#28A745`
- **Error:**
  - HEX: `#DC3545`
  - CSS Var: `hsl(var(--destructive))`
- **Advertencia:**
  - HEX: `#FFC107`

## 2. Tipografía

- **Familia de Fuente Principal:** Inter (importada de Google Fonts).

### Escala Tipográfica
- **H1 (Título Principal):** 32px / Bold
- **H2 (Título de Sección):** 24px / Bold
- **H3 (Subtítulo):** 20px / Semibold
- **Párrafo (Cuerpo de texto):** 16px / Regular
- **Subtítulo/Énfasis:** 14px / Semibold
- **Etiqueta/Subtexto (Formularios):** 12px / Regular