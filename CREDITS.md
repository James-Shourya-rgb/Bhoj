# Credits and scope

The team supplied the Phase 4 training and simulation source, dataset, reports and model in team/bhoj. The integration adds the dashboard, portable inference, check-ins, updated scheduling, storage and cost reporting. The imported files retain their original structure. Current Git history records the import and integration work. It does not reconstruct earlier development timestamps.

OpenAI ChatGPT and Codex assisted with planning, implementation, tests, debugging, documentation and demo preparation. The demo uses Microsoft Zira synthetic narration and screenshots captured during a DynamoDB Local run. The database detail shot formats selected values returned by Boto3. Training data and example event records are synthetic.

## Dependencies

- [Boto3](https://github.com/boto/boto3) and [Botocore](https://github.com/boto/botocore) use Apache-2.0.
- [DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html) is separately downloaded from AWS. Its license and third-party notices are included in the AWS download. The Java runtime and database binaries are excluded from the repository.
- [XGBoost](https://github.com/dmlc/xgboost) uses Apache-2.0. [NumPy](https://numpy.org/), [pandas](https://pandas.pydata.org/), [scikit-learn](https://scikit-learn.org/) and [joblib](https://joblib.readthedocs.io/) use BSD licenses.
- The Phase 4 prototype uses FastAPI (MIT), Uvicorn (BSD-3-Clause) and Streamlit (Apache-2.0).
- OpenCV (Apache-2.0) generated the pass matrices and supports local scanning. Browser checks use Playwright (Apache-2.0) and Pillow (HPND). The demo was assembled using Pillow and FFmpeg via imageio-ffmpeg. No external runtime binaries are redistributed.
