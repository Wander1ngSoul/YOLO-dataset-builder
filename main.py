import os
import glob
import zipfile
import shutil
from dotenv import load_dotenv

load_dotenv()

def create_yolo_dataset():
    images_path = os.getenv(r'IMAGES_PATH')
    labels_path = os.getenv(r'LABELS_PATH')
    output_zip = os.getenv(r'OUTPUT_ZIP')

    image_files = glob.glob(os.path.join(images_path, "*.*"))
    image_files = [f for f in image_files if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
    label_files = glob.glob(os.path.join(labels_path, "*.txt"))

    print(f"Найдено изображений: {len(image_files)}")
    print(f"Найдено меток: {len(label_files)}")

    temp_path = os.getenv(r"TEMP_DATA")
    if os.path.exists(temp_path):
        shutil.rmtree(temp_path)
    os.makedirs(temp_path)
    os.makedirs(os.path.join(temp_path, "images"))

    synced_images, synced_labels = synchronize_files(image_files, label_files, temp_path)

    print(f"После синхронизации:")
    print(f"Изображений: {len(synced_images)}")
    print(f"Меток: {len(synced_labels)}")

    with zipfile.ZipFile(output_zip, 'w', zipfile.ZIP_DEFLATED) as zipf:
        create_config_files(zipf)
        create_directory_structure(zipf, synced_images, synced_labels)
        create_image_lists(zipf, synced_images)

    shutil.rmtree(temp_path)

    print(f"YOLO датасет успешно создан: {output_zip}")
    print("Размер архива: {:.1f} MB".format(os.path.getsize(output_zip) / (1024 * 1024)))
    print("Теперь можно загрузить этот ZIP-файл в CVAT")

def synchronize_files(image_files, label_files, temp_path):
    image_dict = {os.path.splitext(os.path.basename(f))[0]: f for f in image_files}
    label_dict = {os.path.splitext(os.path.basename(f))[0]: f for f in label_files}
    common_names = set(image_dict.keys()) & set(label_dict.keys())

    print(f"Общих имен файлов: {len(common_names)}")

    synced_images = []
    synced_labels = []

    for name in common_names:
        img_src = image_dict[name]
        img_dst = os.path.join(temp_path, "images", os.path.basename(img_src))
        shutil.copy2(img_src, img_dst)
        synced_images.append(img_dst)

        label_src = label_dict[name]
        label_dst = os.path.join(temp_path, "images", os.path.basename(label_src))
        shutil.copy2(label_src, label_dst)
        synced_labels.append(label_dst)

    return synced_images, synced_labels

def create_config_files(zipf):
    obj_names = """indication_black
indication_red
point
series_number
model
rate"""
    zipf.writestr("obj.names", obj_names)
    print("Создан: obj.names")

    obj_data = """classes = 6
train = train.txt
valid = valid.txt
names = obj.names
backup = backup/"""
    zipf.writestr("obj.data", obj_data)
    print("Создан: obj.data")

def create_directory_structure(zipf, image_files, label_files):
    images_added = 0
    labels_added = 0

    for img_file in image_files:
        img_name = os.path.basename(img_file)
        arcname = f"images/{img_name}"
        zipf.write(img_file, arcname)
        images_added += 1

    for label_file in label_files:
        label_name = os.path.basename(label_file)
        arcname = f"images/{label_name}"
        zipf.write(label_file, arcname)
        labels_added += 1

    print(f"Добавлено изображений: {images_added}")
    print(f"Добавлено меток: {labels_added}")

    if images_added != labels_added:
        print("Внимание: количество изображений и меток не совпадает!")
    else:
        print("Количество изображений и меток совпадает!")

def create_image_lists(zipf, image_files):
    if not image_files:
        zipf.writestr("train.txt", "")
        zipf.writestr("valid.txt", "")
        return

    split_index = int(len(image_files) * 0.8)
    train_files = image_files[:split_index]
    valid_files = image_files[split_index:]

    train_content = ""
    for img_file in train_files:
        img_name = os.path.basename(img_file)
        train_content += f"images/{img_name}\n"
    zipf.writestr("train.txt", train_content)
    print(f"Создан: train.txt ({len(train_files)} изображений)")

    valid_content = ""
    for img_file in valid_files:
        img_name = os.path.basename(img_file)
        valid_content += f"images/{img_name}\n"
    zipf.writestr("valid.txt", valid_content)
    print(f"Создан: valid.txt ({len(valid_files)} изображений)")

def check_filename_compatibility(image_files, label_files):
    print("Проверка соответствия имен файлов:")

    image_names = {os.path.splitext(os.path.basename(f))[0] for f in image_files}
    label_names = {os.path.splitext(os.path.basename(f))[0] for f in label_files}

    images_without_labels = image_names - label_names
    if images_without_labels:
        print(f"Предупреждение: {len(images_without_labels)} изображений без меток:")
        for name in list(images_without_labels)[:5]:
            print(f"   {name}.*")
        if len(images_without_labels) > 5:
            print(f"   ... и еще {len(images_without_labels) - 5}")

    labels_without_images = label_names - image_names
    if labels_without_images:
        print(f"Предупреждение: {len(labels_without_images)} меток без изображений:")
        for name in list(labels_without_images)[:5]:
            print(f"   {name}.txt")
        if len(labels_without_images) > 5:
            print(f"   ... и еще {len(labels_without_images) - 5}")

    matching_names = image_names & label_names
    print(f"Совпадающих имен: {len(matching_names)}")

if __name__ == "__main__":
    print("СОЗДАНИЕ YOLO ДАТАСЕТА ДЛЯ CVAT")
    print("Классы: 0-indication_black, 1-indication_red, 2-point, 3-series_number, 4-model, 5-rate")

    base_path = r"C:\Users\ignat\PycharmProjects\Convert\train_data\train_data"
    images_path = os.path.join(base_path, "images")
    labels_path = os.path.join(base_path, "labels")

    image_files = glob.glob(os.path.join(images_path, "*.*"))
    image_files = [f for f in image_files if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp'))]
    label_files = glob.glob(os.path.join(labels_path, "*.txt"))

    check_filename_compatibility(image_files, label_files)
    create_yolo_dataset()

    print("ИНСТРУКЦИЯ ПО ЗАГРУЗКЕ:")
    print("1. Загрузите созданный yolo_dataset.zip в CVAT")
    print("2. Выберите формат 'YOLO 1.1'")
    print("3. Дождитесь завершения импорта")
    print("4. Проверьте, что все аннотации загрузились корректно")
    print("")