import os
from pdf2markdown4llm import PDF2Markdown4LLM

def convert_pdfs_to_md(input_dir="./pdf", output_dir="./md"):
    # Ensure the output directory exists
    os.makedirs(output_dir, exist_ok=True)

    # Initialize converter (you can tweak options)
    converter = PDF2Markdown4LLM(
        remove_headers=False,
        skip_empty_tables=True,
        table_header="### Table"
    )

    # Loop through all PDF files in the input directory
    for filename in os.listdir(input_dir):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(input_dir, filename)
            md_filename = os.path.splitext(filename)[0] + ".md"
            md_path = os.path.join(output_dir, md_filename)

            print(f"Converting: {pdf_path} → {md_path}")

            try:
                # Convert and save Markdown
                markdown_content = converter.convert(pdf_path)
                with open(md_path, "w", encoding="utf-8") as f:
                    f.write(markdown_content)
                print(f"✅ Saved {md_path}")
            except Exception as e:
                print(f"❌ Failed to convert {filename}: {e}")

if __name__ == "__main__":
    convert_pdfs_to_md()
