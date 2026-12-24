FROM public.ecr.aws/lambda/dotnet:8
COPY publish/ ${LAMBDA_TASK_ROOT}/
COPY bin/jwt ${LAMBDA_TASK_ROOT}/bin/jwt
COPY bin/libjwtcheck.so ${LAMBDA_TASK_ROOT}/libjwtcheck.so
CMD ["RequestCheck::RequestCheck.Functions::Checked"]
