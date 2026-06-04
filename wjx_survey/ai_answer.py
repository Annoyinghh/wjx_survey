"""
智能问卷答案生成器
不依赖外部 API，根据问题内容关键词匹配生成合理回答
"""
import random


class AIAnswerGenerator:
    def __init__(self):
        # 常用中文姓氏和名字
        self.surnames = ['张', '王', '李', '刘', '陈', '杨', '赵', '黄', '周', '吴',
                         '徐', '孙', '朱', '马', '胡', '郭', '林', '何', '高', '梁']
        self.given_names = ['伟', '芳', '娜', '秀英', '敏', '静', '丽', '强', '磊', '洋',
                            '艳', '勇', '军', '杰', '涛', '明', '超', '秀兰', '霞', '平',
                            '华', '鑫', '慧', '婷', '雪', '浩', '琳', '晨', '宇', '欣']

        # 根据问题关键词匹配的答案库
        self.keyword_answers = {
            # 姓名相关
            '名字': '_random_name',
            '姓名': '_random_name',
            '称呼': '_random_name',
            # 建议/意见类
            '建议': ['希望产品质量能继续保持', '暂时没有特别的建议', '希望价格更实惠一些',
                     '包装设计可以更好看', '希望多出一些新口味', '目前挺满意的'],
            '意见': ['总体满意', '没什么特别的意见', '希望能有更多优惠活动',
                     '质量不错，继续保持', '包装可以改进一下'],
            '想说': ['挺好的，继续加油', '没什么特别想说的', '产品不错',
                     '希望越做越好', '期待新产品', '整体体验不错'],
            '期望': ['希望品质越来越好', '期待更多创新', '希望价格合理'],
            '感受': ['整体感觉不错', '体验良好', '比较满意'],
            '原因': ['性价比高', '品质好', '习惯使用', '朋友推荐'],
            '评价': ['总体满意', '还不错', '品质可靠', '值得推荐'],
            # 地址/地区
            '地址': ['北京市朝阳区', '上海市浦东新区', '广州市天河区', '深圳市南山区',
                     '杭州市西湖区', '成都市武侯区', '南京市鼓楼区'],
            '城市': ['北京', '上海', '广州', '深圳', '杭州', '成都', '南京', '武汉'],
            '地区': ['华东地区', '华南地区', '华北地区', '西南地区'],
            # 职业
            '职业': ['公司职员', '教师', '工程师', '自由职业', '学生', '公务员'],
            # 手机/电话
            '手机': '_random_phone',
            '电话': '_random_phone',
            '联系方式': '_random_phone',
            # 邮箱
            '邮箱': '_random_email',
            '电子邮件': '_random_email',
            'email': '_random_email',
            # 数字类
            '年龄': ['25', '28', '30', '32', '35', '38'],
            '几岁': ['25', '28', '30', '32', '35'],
            # 通用
            '其他': ['无', '暂无', '没有'],
            '备注': ['无', '暂无'],
            '补充': ['暂无补充', '没有需要补充的'],
        }

        # 默认回答（当没有关键词匹配时）
        self.default_answers = [
            '无', '暂无', '没有特别的想法', '还不错', '满意',
            '一切正常', '挺好的', '没什么问题',
        ]

    def generate_answer(self, question):
        """根据问题内容生成合理回答"""
        question_clean = question.replace('*', '').strip().lower()

        # 按关键词匹配
        for keyword, answers in self.keyword_answers.items():
            if keyword in question_clean:
                if isinstance(answers, str) and answers.startswith('_'):
                    # 调用特殊生成方法
                    return getattr(self, answers)()
                elif isinstance(answers, list):
                    return random.choice(answers)

        # 没有匹配到关键词，返回默认答案
        return random.choice(self.default_answers)

    def _random_name(self):
        """生成随机中文姓名"""
        surname = random.choice(self.surnames)
        given = random.choice(self.given_names)
        return surname + given

    def _random_phone(self):
        """生成随机手机号"""
        prefixes = ['138', '139', '150', '151', '152', '158', '159',
                     '186', '187', '188', '135', '136', '137']
        return random.choice(prefixes) + ''.join([str(random.randint(0, 9)) for _ in range(8)])

    def _random_email(self):
        """生成随机邮箱"""
        name_part = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=random.randint(6, 10)))
        domains = ['qq.com', '163.com', '126.com', 'gmail.com', 'outlook.com']
        return f"{name_part}@{random.choice(domains)}"