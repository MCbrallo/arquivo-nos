# A emigración: que fontes hai, e cal se pode usar

Comprobado o 8 de agosto de 2026, abrindo cada unha.

A emigración é o oco máis grande deste atlas: **é o feito que máis define a
Galicia contemporánea e non aparece nin unha vez**, mentres a curva de
poboación que debuxamos en 313 fichas é exactamente esa historia.

Este documento non propón nada que non se comprobase. Para cada fonte:
que garda, se se pode ler cunha máquina, con que licenza, e que fai falla
para desbloquearla.

---

## A regra que goberna esta fase

**Ningunha fonte estranxeira se serve sen licenza declarada.** É a mesma
regra do resto do proxecto e aquí importa máis, porque son arquivos de
persoas: listas de pasaxeiros con nome, idade, oficio e parroquia de orixe.

E a segunda regra, a mesma do 1936: **agregado por lugar, non por nome**,
agás onde a propia fonte xa sexa pública e nominal por decisión do arquivo
que a custodia. Non se reproduce aquí un padrón de emigrantes.

---

## 1. As escolas da emigración · A MÁS PRÓXIMA

**Que é.** O Consello da Cultura Galega catalogou as escolas levantadas en
aldeas de Galicia cos cartos das sociedades de instrución da Habana, Bos
Aires e Montevideo entre finais do XIX e 1936. Cada unha ten lugar, ano, a
sociedade que a pagou e a cidade americana onde se recadou o diñeiro.

**Por que é a primeira.** Cabe nun ficheiro de trescentas liñas, e permite
debuxar **a liña que une a aldea coa cidade de América**. É a mellor
historia que ten este país para contar nun mapa, e case está feita.

**Estado: bloqueada por permiso.** O aviso legal do Consello aplica a
autorización copyleft só ás páxinas marcadas, e a do catálogo non o está.
**O borrador do correo leva escrito desde o 30 de xullo** en
`docs/CORREOS-PENDENTES.md`, punto 3, e é o único dos tres que segue sen
enviar. Os outros dous (Museo do Pobo e Patrimonio Galego) enviáronse e
concedéronse, e os seus datos xa están no atlas.

**Acción:** enviar ese correo. É unha tarde e desbloquea a fase.

---

## 2. Arquivo da Emigración Galega (Consello da Cultura Galega)

**Que é.** O arquivo de referencia: fondos escritos, audiovisuais e orais,
a revista *Estudios Migratorios* desde 1995, e un buscador en liña.

**Estado: consulta si, dato non.** O que hai é un formulario de consulta e
PDF descargables. Non hai API, nin OAI-PMH, nin volcado.

**Acción:** o mesmo correo do punto 1 pode pedir as dúas cousas.

---

## 3. CEMLA · Centro de Estudios Migratorios Latinoamericanos (Bos Aires)

**Que é.** A entrada de inmigrantes polo porto de Bos Aires, **de 1882 a
1950**, con nome, apelidos, lugar de nacemento, idade, estado civil,
profesión, relixión, porto de orixe, barco e data de chegada.

**É a fonte máis rica que existe para a emigración galega a América.**

**Estado: buscador por apelido, sen API.** Consúltase de un en un. Non hai
volcado nin servizo de datos.

**Acción:** escribir ao CEMLA e preguntar se hai vía de acceso agregado.
O que a nós nos interesa **non son os nomes**: é cantas persoas saíron de
cada parroquia e a onde foron. Un agregado por lugar de nacemento é
exactamente o que se pode pedir sen tocar dato persoal, e é máis doado de
conceder ca o volcado.

---

## 4. Portal Movimientos Migratorios Iberoamericanos (PARES, Ministerio de Cultura)

**Que é.** Non é unha base de datos: é un **directorio de arquivos**. Di
onde está cada fondo migratorio, país a país. Para Arxentina lista o
Archivo General de la Nación (rexistros de pasaxeiros de 1821 a 1869), o
CEMLA (1882 a 1950), a Dirección Nacional de Migraciones (1881 a 1951) e o
Museo Hotel de Inmigrantes.

**Estado: útil como mapa de fontes, non como dato.** Non declara API,
volcado nin licenza de reutilización.

**Valor real:** aforra meses de busca. É a lista de a quen hai que escribir.

---

## 5. O IGE · **A FONTE DESBLOQUEADA, e é a boa**

Comprobado o 8 de agosto de 2026 no propio catálogo do IGE.

O Instituto Galego de Estatística publica, dentro da operación
**Indicadores migratorios** (código 0201008), esta táboa:

> **COD 9816** — «Distribución por grupos de idade e sexo dos galegos e das
> galegas residentes no estranxeiro **segundo o lugar de nacemento**.
> Galicia, provincias, comarcas e **concellos**»

Iso é, literalmente, **cantos galegos vivos fóra de España naceron en cada
un dos 313 concellos**, por idade e sexo. É a emigración medida por lugar
de orixe, á escala das nosas fichas.

E ao seu carón:

| Táboa | Que dá |
|---|---|
| **9816** | residentes no estranxeiro **por concello de nacemento** |
| 9825 | residentes no estranxeiro por lugar de residencia |
| 9815 | residentes no estranxeiro, total por concello |
| 9872 | novas inscricións no PERE por lugar de nacemento (ata comarca) |
| 9873 | novas inscricións no PERE por lugar de residencia (ata comarca) |

**Non fai falla pedirlle permiso a ninguén.** O IGE é a mesma fonte da que
xa sacamos a serie de poboación (táboa 1558), cos seus termos verificados e
o seu aviso obrigatorio xa publicado na folla de fontes. O conector é o
mesmo patrón que xa existe en `packages/ingest/arquivo_nos_ingest/ige.py`.

**Isto é o que hai que facer primeiro de toda a fase.** Non depende de
correos, nin de arquivos estranxeiros, nin de dixitalizacións. É un
conector e unha capa.

**A cautela:** o PERE conta a xente **viva e inscrita hoxe**. Non é a
emigración histórica: é o que dela queda. Un concello que baleirou en 1960
e cuxos emigrantes xa morreron sae baixo. **Iso dise**, ou a cifra
entenderíase ao revés.

---

## 5 bis. Secretaría Xeral da Emigración (Xunta de Galicia)

Rexistro de entidades galegas no exterior e programas de retorno. A
estatística que publica é a que serve o IGE no punto anterior. Queda como
fonte de contexto e de entidades, non de cifras.

---

## 6. O que xa temos e non estamos a usar como emigración

Isto non precisa permiso de ninguén, porque xa está no atlas:

  · **A curva de poboación de cada concello.** Cando un concello perde o
    oitenta por cento do seu máximo, esa é a emigración. Hoxe dise que
    perdeu; non se di a onde foi.
  · **As 38 aldeas asolagadas e as aldeas baleiras.** Xa contadas.
  · **A fame de 1853**, que xa é un fito e que o propio arquivo sinala como
    o comezo da emigración masiva.
  · **1959, a emigración á Europa industrial**, que tamén é fito.

**Unha idea que non custa permiso:** a ficha de cada concello podería dicir,
coa curva que xa ten, cantas persoas «faltan» respecto do seu máximo, e
dicir que iso é o que se chama emigración. Non é un dato novo: é nomear o
que a curva xa ensina.

---

## Orde recomendada

1. **A táboa 9816 do IGE** (punto 5). Non depende de ninguén, e dá a
   emigración por concello de nacemento. É un conector.
2. **Enviar o correo ao Consello da Cultura** (punto 1). É unha tarde, e
   desbloquea as trescentas escolas.
3. **Escribir ao CEMLA pedindo agregado por lugar de nacemento** (punto 3).
4. Coas escolas concedidas, debuxar as liñas Galicia a América.

**Porta pendente:** `emigracion-fontes.py`, que esixirá licenza declarada e
verificada por fonte estranxeira antes de servir nada. Escríbese cando haxa
a primeira fonte que servir, non antes: unha porta que non garda nada é
unha porta que se esquece.
