import uvicorn


def main() -> None:
    uvicorn.run("ecommerce_service.app:app", host="127.0.0.1", port=18001)


if __name__ == "__main__":
    main()
