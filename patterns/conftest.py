def pytest_addoption(parser):
    parser.addoption(
        "--write-golden",
        action="store_true",
        help="rigenera patterns/pq_golden.csv da colour-science invece di confrontarlo",
    )
