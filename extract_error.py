with open('logs/BOT_TRAIN_DEMO_DEFAULT_2026-04-10_01-36-16_1609810001.log', 'r', encoding='utf-16') as f:
    lines = f.readlines()

# Buscar Traceback y mostrar desde ahí
for i, line in enumerate(lines):
    if 'Traceback' in line:
        # Mostrar 80 líneas desde el traceback y guardar en archivo
        with open('traceback_error.txt', 'w') as out:
            for j in range(i, min(i + 80, len(lines))):
                out.write(lines[j])
                print(lines[j], end='')
        break
